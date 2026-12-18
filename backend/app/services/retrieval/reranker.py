import math
from functools import lru_cache

from app.core.config import get_settings
from app.core.logging import logger


@lru_cache
def get_reranker():
    from sentence_transformers import CrossEncoder

    return CrossEncoder(get_settings().reranker_model, local_files_only=True)


def normalize_logit(score: float) -> float:
    return 1 / (1 + math.exp(-max(-60, min(60, score))))


def rerank(query: str, candidates: list[dict]) -> list[dict]:
    if not candidates or not get_settings().enable_reranker:
        return candidates
    try:
        from torch.nn import Identity

        logits = get_reranker().predict(
            [(query, item["content"]) for item in candidates],
            activation_fn=Identity(),
        )
        ranked = [
            {**item, "rerank_score": normalize_logit(float(logit))}
            for item, logit in zip(candidates, logits, strict=True)
        ]
        return sorted(ranked, key=lambda hit: hit["rerank_score"], reverse=True)
    except Exception as exc:
        logger.warning("重排序不可用，保留 RRF 排名 %s", type(exc).__name__)
        return candidates
