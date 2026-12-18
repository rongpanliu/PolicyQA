from collections.abc import Iterator
from pathlib import Path

from docx import Document
from pypdf import PdfReader


def extract_pages(path: Path) -> Iterator[tuple[int | None, str]]:
    if path.suffix == ".pdf":
        with path.open("rb") as stream:
            for page, sheet in enumerate(PdfReader(stream).pages, 1):
                yield page, sheet.extract_text() or ""
    elif path.suffix == ".docx":
        yield None, "\n".join(p.text for p in Document(path).paragraphs)
    else:
        yield None, path.read_text(encoding="utf-8-sig")
