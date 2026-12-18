import sys
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.database import SessionLocal
from app.services.document.document_service import rebuild_index

if __name__ == "__main__":
    with SessionLocal() as db:
        print({"indexed_chunks": rebuild_index(db)})
