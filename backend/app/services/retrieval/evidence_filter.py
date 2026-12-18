from sqlalchemy.orm import Session

from app.repositories.chunk_repository import parent_texts


def filter_evidence(candidates: list[dict], min_score: float) -> list[dict]:
    evidence = []
    for item in candidates:
        score = item.get("rerank_score")
        if score is None:
            score = min(1.0, item["rrf_score"] * 30) if "rrf_score" in item else item["score"]
        if score >= min_score:
            evidence.append({**item, "evidence_score": score})
    return evidence


def expand_parent_context(db: Session, evidence: list[dict], limit: int) -> list[dict]:
    ids = {hit["metadata"]["parent_id"] for hit in evidence if hit["metadata"].get("parent_id")}
    parents = parent_texts(db, ids)
    expanded = []
    seen = set()
    for hit in evidence:
        parent_id = hit["metadata"].get("parent_id")
        key = parent_id or hit["chunk_id"]
        if key in seen:
            continue
        seen.add(key)
        expanded.append({
            **hit,
            "child_content": hit["content"],
            "content": parents.get(parent_id, hit["content"]),
        })
        if len(expanded) >= limit:
            break
    return expanded
