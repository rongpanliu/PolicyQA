from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessError
from app.models.document import PolicyDocument
from app.schemas.chat import RetrievalFilters


def get_document(db: Session, document_id: str, *, lock=False) -> PolicyDocument:
    doc = db.get(PolicyDocument, document_id, with_for_update=lock or None)
    if doc is None:
        raise BusinessError("文档不存在", 404)
    return doc


def list_documents(db: Session):
    return db.scalars(select(PolicyDocument).order_by(PolicyDocument.created_at.desc())).all()


def ready_versions(db: Session, filters: RetrievalFilters) -> dict[str, int]:
    doc = PolicyDocument
    query = select(doc.id, doc.index_version).where(doc.status == "ready")
    if filters.document_ids:
        query = query.where(doc.id.in_(filters.document_ids))
    if filters.topic:
        query = query.where(doc.topic == filters.topic)
    if filters.effective_before:
        query = query.where(doc.effective_date <= filters.effective_before)
    return dict(db.execute(query).all())
