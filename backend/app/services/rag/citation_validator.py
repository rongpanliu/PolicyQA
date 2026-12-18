import re

LABEL = re.compile(r"\[([0-9]+)\]")


def validate_citations(answer: str, evidence: list[dict]) -> tuple[str, list[dict]]:
    citations = {}

    def validate(match: re.Match) -> str:
        label = match.group(1)
        if len(label) > len(str(len(evidence))) or not 1 <= int(label) <= len(evidence):
            return ""
        hit = evidence[int(label) - 1]
        meta = hit["metadata"]
        citations[label] = {
            "label": label,
            "chunk_id": hit["chunk_id"],
            "document_id": meta["document_id"],
            "filename": meta["filename"],
            "section": meta.get("section") or None,
            "page": meta.get("page") or None,
            "quote": hit["child_content"][:500],
            "score": hit["evidence_score"],
        }
        return match.group()

    cleaned = LABEL.sub(validate, answer).strip()
    if not LABEL.sub("", cleaned).strip():
        return "", []
    return cleaned, list(citations.values())
