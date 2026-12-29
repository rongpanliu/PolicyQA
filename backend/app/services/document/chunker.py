import re
from collections.abc import Iterator

from langchain_text_splitters import RecursiveCharacterTextSplitter

HEADING = re.compile(
    r"(?m)^[ \t]*(?:#{1,6}[ \t]+|第[一二三四五六七八九十百零〇\d]+[章节条]|"
    r"[一二三四五六七八九十]+[、.]|\d+[、.](?!\d)).*$"
)


def split_policy_text(
    text: str, parent_size: int = 1200, child_size: int = 420, child_overlap: int = 80
) -> Iterator[tuple[str | None, str, list[str]]]:
    separators = ["\n\n", "\n", "。", "！", "？", "；", "，", " ", ""]
    parents = RecursiveCharacterTextSplitter(
        chunk_size=parent_size, chunk_overlap=0, separators=separators
    )
    children = RecursiveCharacterTextSplitter(
        chunk_size=child_size, chunk_overlap=child_overlap, separators=separators
    )
    headings = [
        (m.start(), m.group().strip().lstrip("#").strip()[:255])
        for m in HEADING.finditer(text)
    ]
    if not headings or headings[0][0] > 0:
        headings.insert(0, (0, None))
    headings.append((len(text), None))
    for (start, title), (end, _) in zip(headings, headings[1:]):
        for parent in parents.split_text(text[start:end].strip()):
            yield title, parent, children.split_text(parent)
