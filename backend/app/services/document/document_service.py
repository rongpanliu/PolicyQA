from datetime import date
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.clients.milvus import add_chunks, delete_vectors
from app.core.config import get_settings
from app.core.exceptions import BusinessError
from app.core.logging import logger
from app.models.base import new_id
from app.models.document import PolicyDocument
from app.repositories import chunk_repository, document_repository
from app.schemas.chat import RetrievalFilters
from app.services.document.ingestion import save_chunks
from app.utils.file import save_upload


def _cleanup_version(document_id: str, version: int) -> None:
    try:
        delete_vectors(document_id, version)
    except Exception:
        logger.warning("未能清理文档 %s 的非活动索引版本 %s", document_id, version)


def ingest_upload(
    db: Session, file: UploadFile, topic: str | None, effective_date: date | None
) -> PolicyDocument:
    if not get_settings().openai_api_key:
        raise BusinessError("请在后端配置 OPENAI_API_KEY", 503)
    document_id = new_id()
    filename, path = save_upload(file, document_id)
    doc = PolicyDocument(
        id=document_id, filename=filename, stored_path=str(path),
        content_type=file.content_type or "application/octet-stream",
        topic=topic, effective_date=effective_date,
    )
    try:
        db.add(doc)
        db.commit()
    except Exception:
        db.rollback()
        path.unlink(missing_ok=True)
        raise

    doc.status = "processing"
    db.commit()
    children = []
    try:
        children = save_chunks(db, doc)
        add_chunks(doc, children, doc.index_version)
        doc.status = "ready"
        db.commit()
    except Exception as exc:
        db.rollback()
        if children:
            _cleanup_version(document_id, doc.index_version)
        stage = "向量索引写入" if children else "文档解析与分块"
        doc.status = "failed"
        doc.error_message = str(exc) if isinstance(exc, BusinessError) else f"{stage}失败"
        logger.error("文档 %s 处理失败 %s", document_id, type(exc).__name__)
        db.commit()
    return doc


def delete_document(db: Session, document_id: str) -> None:
    doc = document_repository.get_document(db, document_id, lock=True)
    if doc.status in {"pending", "processing"}:
        raise BusinessError("文档正在处理", 409)
    doc.status = "processing"
    db.commit()
    try:
        if doc.chunk_count:
            delete_vectors(doc.id)
        Path(doc.stored_path).unlink(missing_ok=True)
        db.delete(doc)
        db.commit()
    except Exception as exc:
        db.rollback()
        doc.status = "failed"
        doc.error_message = "清理文档失败"
        db.commit()
        raise BusinessError(doc.error_message, 500) from exc


def rebuild_index(db: Session) -> int:
    if not get_settings().openai_api_key:
        raise BusinessError("请在后端配置 OPENAI_API_KEY", 503)
    total = 0
    for document_id in document_repository.ready_versions(db, RetrievalFilters()):
        doc = document_repository.get_document(db, document_id, lock=True)
        if doc.status != "ready":
            continue
        children = chunk_repository.list_chunks(db, doc.id, children_only=True)
        old_version = doc.index_version
        try:
            add_chunks(doc, children, old_version + 1)
            doc.index_version = old_version + 1
            db.commit()
        except Exception as exc:
            db.rollback()
            _cleanup_version(document_id, old_version + 1)
            raise BusinessError("重建索引失败，保留原版本", 503) from exc
        _cleanup_version(document_id, old_version)
        total += len(children)
    return total
