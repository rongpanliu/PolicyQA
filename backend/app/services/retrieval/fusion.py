def reciprocal_rank_fusion(*rankings: list[dict], k: int = 60) -> list[dict]:
    fused = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, 1):
            hit = fused.setdefault(item["chunk_id"], {**item, "rrf_score": 0.0})
            hit["rrf_score"] += 1 / (k + rank)
    return sorted(fused.values(), key=lambda item: item["rrf_score"], reverse=True)
