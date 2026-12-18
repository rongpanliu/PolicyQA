from datetime import date

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_session
from app.repositories import chunk_repository, document_repository
from app.schemas.document import ChunkOut, DocumentOut
from app.services.document import document_service

router = APIRouter(prefix="/documents", tags=["文档管理"])


@router.post("/", response_model=DocumentOut)
def upload_document(
    file: UploadFile = File(...),
    topic: str | None = Form(None, max_length=100),
    effective_date: date | None = Form(None),
    db: Session = Depends(get_session),
):
    return document_service.ingest_upload(db, file, topic, effective_date)


@router.get("/", response_model=list[DocumentOut])
def list_documents(db: Session = Depends(get_session)):
    return document_repository.list_documents(db)


@router.post("/rebuild")
def rebuild_index(db: Session = Depends(get_session)):
    return {"indexed_chunks": document_service.rebuild_index(db)}


@router.get("/{document_id}", response_model=DocumentOut)
def document_detail(document_id: str, db: Session = Depends(get_session)):
    return document_repository.get_document(db, document_id)


@router.get("/{document_id}/chunks", response_model=list[ChunkOut])
def document_chunks(document_id: str, db: Session = Depends(get_session)):
    document_repository.get_document(db, document_id)
    return chunk_repository.list_chunks(db, document_id)


@router.post("/{document_id}/retry", response_model=DocumentOut)
def retry_upload(document_id: str, db: Session = Depends(get_session)):
    return document_service.retry_upload(db, document_id)


@router.delete("/{document_id}", status_code=204)
def remove_document(document_id: str, db: Session = Depends(get_session)):
    document_service.delete_document(db, document_id)
