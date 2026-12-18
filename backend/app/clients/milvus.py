from functools import lru_cache

from langchain_milvus import Milvus

from app.clients.embedding import get_embeddings
from app.core.config import BACKEND_ROOT, get_settings
from app.models.chunk import DocumentChunk
from app.models.document import PolicyDocument


@lru_cache
def get_vector_store() -> Milvus:
    settings = get_settings()
    uri = settings.milvus_uri
    connection_args = {}
    if not uri:
        directory = BACKEND_ROOT / settings.milvus_path
        directory.mkdir(parents=True, exist_ok=True)
        uri = str(directory / "milvus_demo.db")
        # Lite 在同一进程中运行，空闲期间无需通过 gRPC 发送保活心跳。
        connection_args["grpc_options"] = {
            "grpc.keepalive_permit_without_calls": 0,
            "grpc.keepalive_time_ms": 300_000,
        }
    index = (
        {"index_type": "HNSW", "metric_type": "COSINE", "params": {"M": 16, "efConstruction": 128}}
        if settings.milvus_uri else
        {"index_type": "FLAT", "metric_type": "COSINE", "params": {}}
    )
    # 各嵌入模型单独建集合，避免旧向量维度或语义空间不兼容。
    collection = "policy_chunks_openai_" + settings.openai_embedding_model.replace("-", "_")
    return Milvus(
        embedding_function=get_embeddings(),
        collection_name=collection,
        connection_args={"uri": uri, **connection_args},
        index_params=index,
        auto_id=False,
        consistency_level="Strong",
    )


def add_chunks(doc: PolicyDocument, chunks: list[DocumentChunk], version: int) -> None:
    store = get_vector_store()
    for start in range(0, len(chunks), 20):
        batch = chunks[start:start + 20]
        metadata = [
            {
                "document_id": doc.id,
                "index_version": version,
                "chunk_id": chunk.id,
                "parent_id": chunk.parent_id or "",
                "filename": doc.filename,
                "topic": doc.topic or "",
                "effective_date": doc.effective_date.isoformat() if doc.effective_date else "",
                "section": chunk.section or "",
                "page": chunk.page or 0,
            }
            for chunk in batch
        ]
        store.add_texts(
            texts=[chunk.content for chunk in batch],
            metadatas=metadata,
            ids=[f"{chunk.id}:{version}" for chunk in batch],
        )


def delete_vectors(document_id: str, version: int | None = None) -> None:
    store = get_vector_store()
    if store.col is None:
        return
    expr = f'document_id == "{document_id}"'
    if version is not None:
        expr += f" and index_version == {version}"
    store.delete(expr=expr)
