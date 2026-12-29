from pathlib import Path

from sqlalchemy.orm import Session

from app.core.exceptions import BusinessError
from app.models.base import new_id
from app.models.chunk import DocumentChunk
from app.models.document import PolicyDocument
from app.services.document.chunker import split_policy_text
from app.services.document.cleaner import clean_markdown
from app.services.document.parser import read_markdown_pages


def save_chunks(db: Session, doc: PolicyDocument, markdown: Path) -> list[DocumentChunk]:
    children = []
    parents = []
    ordinal = 0
    cleaned = clean_markdown(markdown)
    for page, text in read_markdown_pages(cleaned):
        for section, parent_text, parts in split_policy_text(text, 1200, 420, 80):
            source = dict(document_id=doc.id, section=section, page=page)
            parent = DocumentChunk(
                **source, id=new_id(), ordinal=ordinal, content=parent_text, is_parent=True
            )
            parents.append(parent)
            ordinal += 1
            for part in parts:
                children.append(DocumentChunk(
                    **source, id=new_id(), ordinal=ordinal, parent_id=parent.id,
                    content=part, is_parent=False,
                ))
                ordinal += 1
    if not children:
        raise BusinessError("跳过首页并清洗后没有可入库的正文")
    db.add_all(parents)
    db.flush()
    db.add_all(children)
    doc.chunk_count = ordinal
    db.flush()
    return children
