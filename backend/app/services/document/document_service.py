from datetime import date
from pathlib import Path

from fastapi import UploadFile
from openai import APIConnectionError, AuthenticationError, RateLimitError
from pymilvus.exceptions import MilvusException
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

    return _index_upload(db, doc)


def retry_upload(db: Session, document_id: str) -> PolicyDocument:
    if not get_settings().openai_api_key:
        raise BusinessError("请在后端配置 OPENAI_API_KEY", 503)
    doc = document_repository.get_document(db, document_id, lock=True)
    if doc.status != "failed" or doc.chunk_count or doc.error_message == "清理文档失败":
        raise BusinessError("只能重试入库失败的文档", 409)
    if not Path(doc.stored_path).is_file():
        raise BusinessError("原始文件已不存在，请重新上传", 404)
    doc.index_version += 1
    return _index_upload(db, doc)


def _index_upload(db: Session, doc: PolicyDocument) -> PolicyDocument:
    document_id = doc.id
    doc.status = "processing"
    doc.error_message = None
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
        status = 503 if children else 400
        if isinstance(exc, MilvusException):
            target = "Milvus 服务连接" if get_settings().milvus_uri else "Milvus Lite 数据目录和访问权限"
            doc.error_message = f"向量索引写入失败，请检查{target}"
        elif isinstance(exc, AuthenticationError):
            doc.error_message = "OpenAI 密钥认证失败，请检查后端配置"
        elif isinstance(exc, RateLimitError):
            doc.error_message = "OpenAI 请求受限，请检查额度或稍后重试"
        elif isinstance(exc, APIConnectionError):
            doc.error_message = "无法连接 OpenAI 向量服务，请检查网络"
        elif isinstance(exc, BusinessError):
            doc.error_message = str(exc)
            status = exc.status
        else:
            doc.error_message = f"{stage}失败"
        logger.error("文档 %s %s失败 %s", document_id, stage, type(exc).__name__)
        db.commit()
        raise BusinessError(doc.error_message, status) from exc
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
