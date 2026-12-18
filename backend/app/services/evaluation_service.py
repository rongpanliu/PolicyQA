import json
import re
from statistics import mean

from sqlalchemy.orm import Session

from app.clients.llm_factory import invoke_text
from app.core.database import SessionLocal
from app.core.exceptions import BusinessError
from app.core.logging import logger
from app.models.base import now
from app.models.evaluation import EvaluationCase, EvaluationDataset, EvaluationResult, EvaluationRun
from app.prompts.judge import JUDGE_PROMPT
from app.repositories import evaluation_repository as repository
from app.schemas.chat import RetrievalFilters
from app.schemas.config import ModelConfigOut
from app.schemas.evaluation import DatasetCreate, RunCreate, RunOut
from app.services.config_service import get_model_config
from app.services.rag.rag_service import RAGAnswer, answer_question

FACT = re.compile(r"\d{4}年\d{1,2}月\d{1,2}日|\d+(?:\.\d+)?(?:%|万元|元|天|日|个月|年)?")
LABEL = re.compile(r"\[\d+\]")


def create_dataset(db: Session, payload: DatasetCreate) -> dict:
    dataset = EvaluationDataset(name=payload.name, description=payload.description)
    db.add(dataset)
    db.flush()
    for case in payload.cases:
        db.add(EvaluationCase(
            dataset_id=dataset.id, metadata_json=case.metadata,
            **case.model_dump(exclude={"metadata"}),
        ))
    db.commit()
    return {"id": dataset.id, "name": dataset.name, "case_count": len(payload.cases)}


def create_run(db: Session, payload: RunCreate) -> EvaluationRun:
    if db.get(EvaluationDataset, payload.dataset_id) is None:
        raise BusinessError("评估数据集不存在", 404)
    config = payload.model_dump(exclude={"dataset_id", "name"})
    config["model"] = get_model_config(db).model_dump()
    run = EvaluationRun(name=payload.name, dataset_id=payload.dataset_id, rag_config=config)
    db.add(run)
    db.commit()
    return run


def citation_coverage(answer: str) -> float:
    factual = [
        line for line in re.split(r"[。！？\n]+", answer)
        if re.search(r"\d|条件|材料|期限|标准|应当|不得|可以|补贴|申请", LABEL.sub("", line))
    ]
    if not factual:
        return 1.0
    return sum(bool(LABEL.search(line)) for line in factual) / len(factual)


def calculate_metrics(
    case: EvaluationCase, result: RAGAnswer, retrieved: list[str], cited: list[str], k: int
) -> dict:
    expected = set(case.expected_chunk_ids)
    facts = set(FACT.findall(case.reference_answer))
    found = set(FACT.findall(LABEL.sub("", result.answer)))
    coverage = citation_coverage(result.answer)
    return {
        "recall_at_k": len(expected.intersection(retrieved[:k])) / len(expected) if expected else 1.0,
        "mrr": next((1 / i for i, key in enumerate(retrieved, 1) if key in expected), 0.0),
        "citation_precision": len(set(cited).intersection(retrieved)) / len(set(cited)) if cited else 0.0,
        "citation_coverage": coverage,
        "refusal_accuracy": float(result.refused == case.should_refuse),
        "factual_accuracy": len(facts & found) / len(facts) if facts else 1.0,
        "hallucination_rate": 0.0 if result.refused else 1 - coverage,
    }


def judge_answer(model: ModelConfigOut, case: EvaluationCase, result: RAGAnswer) -> dict:
    context = "\n".join(hit["content"] for hit in result.trace["final_evidence"])
    prompt = JUDGE_PROMPT.format(
        question=case.question, reference=case.reference_answer,
        context=context, answer=result.answer,
    )
    try:
        output, _ = invoke_text(model, prompt)
        match = re.search(r"\{.*\}", output, re.S)
        if match:
            data = json.loads(match.group())
            if isinstance(data, dict):
                return data
    except Exception as exc:
        logger.warning("模型评审失败 %s", type(exc).__name__)
    return {"error": "未取得有效评审结果"}


def evaluate_case(run: EvaluationRun, case: EvaluationCase, db: Session) -> EvaluationResult:
    config = run.rag_config
    model = ModelConfigOut.model_validate(config["model"])
    result = answer_question(
        db, case.question, RetrievalFilters(), model=model, mode=config["mode"],
        top_k=config["top_k"], rerank_top_k=config["rerank_top_k"],
        min_score=config["min_evidence_score"],
    )
    retrieved = [hit["chunk_id"] for hit in result.trace["final_evidence"]]
    cited = [hit["chunk_id"] for hit in result.citations]
    metrics = calculate_metrics(case, result, retrieved, cited, config["top_k"])
    judge = judge_answer(model, case, result) if config["enable_judge"] else {}
    for key in ("faithfulness", "relevance"):
        if isinstance(judge.get(key), (int, float)) and 0 <= judge[key] <= 1:
            metrics[key] = judge[key]
    return EvaluationResult(
        run_id=run.id, case_id=case.id, answer=result.answer, refused=result.refused,
        retrieved_chunk_ids=retrieved, cited_chunk_ids=cited, metrics=metrics,
        judge_score=judge, trace=result.trace, latency_ms=result.latency_ms,
        token_usage=result.token_usage,
    )


def aggregate_metrics(results: list[EvaluationResult]) -> dict:
    if not results:
        return {"case_count": 0}
    names = {key for result in results for key in result.metrics}
    return {
        "case_count": len(results),
        "average_latency_ms": round(mean(row.latency_ms for row in results), 2),
        **{
            key: round(mean(row.metrics[key] for row in results if key in row.metrics), 4)
            for key in names
        },
    }


def execute_evaluation_run(run_id: str) -> None:
    with SessionLocal() as db:
        run = repository.get_run(db, run_id)
        run.status = "running"
        run.started_at = now()
        db.commit()
        try:
            results = []
            for case in repository.list_cases(db, run.dataset_id):
                row = evaluate_case(run, case, db)
                db.add(row)
                db.commit()
                results.append(row)
            run.metrics = aggregate_metrics(results)
            run.status = "completed"
            run.completed_at = now()
            db.commit()
        except Exception as exc:
            db.rollback()
            logger.error("评估任务 %s 失败 %s", run_id, type(exc).__name__)
            run.status = "failed"
            run.error_message = str(exc) if isinstance(exc, BusinessError) else "评估执行失败"
            run.completed_at = now()
            db.commit()


def run_detail(db: Session, run_id: str) -> dict:
    run = repository.get_run(db, run_id)
    results = [
        {
            "case_id": case.id, "question": case.question, "reference_answer": case.reference_answer,
            "expected_chunk_ids": case.expected_chunk_ids, "should_refuse": case.should_refuse,
            "answer": row.answer, "refused": row.refused, "retrieved_chunk_ids": row.retrieved_chunk_ids,
            "cited_chunk_ids": row.cited_chunk_ids, "metrics": row.metrics, "judge_score": row.judge_score,
            "trace": row.trace, "latency_ms": row.latency_ms, "token_usage": row.token_usage,
        }
        for row, case in repository.list_results(db, run_id)
    ]
    return {**RunOut.model_validate(run).model_dump(), "results": results}
