from concurrent.futures import ThreadPoolExecutor

from sqlalchemy.orm import Session

from app.repositories.document_repository import ready_versions
from app.schemas.chat import RetrievalFilters
from app.services.retrieval.bm25_search import keyword_search
from app.services.retrieval.evidence_filter import expand_parent_context, filter_evidence
from app.services.retrieval.fusion import reciprocal_rank_fusion
from app.services.retrieval.reranker import rerank
from app.services.retrieval.vector_search import vector_search


def retrieve(
    db: Session, query: str, filters: RetrievalFilters, *,
    mode: str, top_k: int, rerank_top_k: int, min_score: float,
) -> dict:
    versions = ready_versions(db, filters)
    keywords = []
    if mode == "vector" or not versions:
        vectors = vector_search(query, versions, top_k)
        fused = vectors
    else:
        # 只有关键词检索访问当前 Session，向量查询独立执行。
        with ThreadPoolExecutor(max_workers=1) as pool:
            job = pool.submit(vector_search, query, versions, top_k)
            keywords = keyword_search(db, query, list(versions), top_k)
            vectors = job.result()
        fused = reciprocal_rank_fusion(vectors, keywords)

    candidates = fused[:max(top_k, rerank_top_k)]
    if mode in {"hybrid_rerank", "full"}:
        candidates = rerank(query, candidates)
    evidence = filter_evidence(candidates, min_score if mode == "full" else -1.0)
    return {
        "vector_results": vectors,
        "keyword_results": keywords,
        "fused_results": fused,
        "final_evidence": expand_parent_context(db, evidence, rerank_top_k),
    }
