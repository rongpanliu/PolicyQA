from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.chunk import DocumentChunk
from app.models.document import PolicyDocument


def list_chunks(db: Session, document_id: str, *, children_only=False):
    query = select(DocumentChunk).where(DocumentChunk.document_id == document_id)
    if children_only:
        query = query.where(DocumentChunk.is_parent.is_(False))
    return db.scalars(query.order_by(DocumentChunk.ordinal)).all()


def keyword_rows(db: Session, document_ids: list[str]):
    query = (
        select(DocumentChunk, PolicyDocument.filename)
        .join(PolicyDocument, DocumentChunk.document_id == PolicyDocument.id)
        .where(DocumentChunk.document_id.in_(document_ids), DocumentChunk.is_parent.is_(False))
    )
    return db.execute(query).all()


def parent_texts(db: Session, ids: set[str]) -> dict[str, str]:
    if not ids:
        return {}
    query = select(DocumentChunk.id, DocumentChunk.content).where(DocumentChunk.id.in_(ids))
    return dict(db.execute(query).all())
