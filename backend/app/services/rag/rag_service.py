from dataclasses import dataclass
from time import perf_counter

from sqlalchemy.orm import Session

from app.clients.llm_factory import invoke_text
from app.core.config import get_settings
from app.core.exceptions import BusinessError
from app.prompts.answer import REFUSAL_TEXT, answer_prompt
from app.schemas.chat import RetrievalFilters
from app.schemas.config import ModelConfigOut
from app.services.config_service import get_model_config
from app.services.rag.citation_validator import validate_citations
from app.services.rag.query_rewrite import rewrite_query
from app.services.retrieval.retrieval_service import retrieve


@dataclass
class RAGAnswer:
    answer: str
    refused: bool
    citations: list[dict]
    trace: dict
    latency_ms: int
    token_usage: dict


def answer_question(
    db: Session, question: str, filters: RetrievalFilters, *,
    mode: str = "full", top_k: int = 8, rerank_top_k: int | None = None,
    min_score: float | None = None, model: ModelConfigOut | None = None,
) -> RAGAnswer:
    started = perf_counter()
    settings = get_settings()
    model = model or get_model_config(db)
    if not settings.openai_api_key:
        raise BusinessError("请在后端配置 OPENAI_API_KEY", 503)
    query = rewrite_query(question, model)
    trace = retrieve(
        db, query, filters, mode=mode, top_k=top_k,
        rerank_top_k=rerank_top_k or settings.rerank_top_k,
        min_score=settings.min_evidence_score if min_score is None else min_score,
    )
    trace.update(original_query=question, rewrite_question=query)
    evidence = trace["final_evidence"]
    usage = {}
    citations = []
    reason = None
    if not evidence:
        reason = "没有足够的政策证据"
    else:
        answer, usage = invoke_text(model, answer_prompt(question, evidence))
        answer, citations = validate_citations(answer, evidence)
        if not answer or (mode == "full" and not citations):
            reason = "回答缺少有效引用"
    if reason:
        answer = REFUSAL_TEXT
        trace["refusal_reason"] = reason
    trace["citation_validation"] = {
        "valid": bool(citations), "cited_indexes": [int(c["label"]) for c in citations]
    }
    return RAGAnswer(
        answer, bool(reason), citations, trace, int((perf_counter() - started) * 1000), usage
    )
