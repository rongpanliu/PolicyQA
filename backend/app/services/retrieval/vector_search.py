import json
from collections import defaultdict

from app.clients.milvus import get_vector_store


def vector_search(query: str, versions: dict[str, int], top_k: int) -> list[dict]:
    if not versions:
        return []
    # 文档 ID 和活动版本来自 MySQL，避免重建期间召回不同版本的同一分块。
    groups = defaultdict(list)
    for document_id, version in versions.items():
        groups[version].append(document_id)
    expr = " or ".join(
        f"(document_id in {json.dumps(ids)} and index_version == {version})"
        for version, ids in groups.items()
    )
    results = get_vector_store().similarity_search_with_score(query, k=top_k, expr=expr)
    return [
        {
            "chunk_id": doc.metadata["chunk_id"],
            "content": doc.page_content,
            "metadata": doc.metadata,
            "score": float(score),
            "source": "vector",
        }
        for doc, score in results
    ]
