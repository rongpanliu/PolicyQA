from rank_bm25 import BM25Okapi
from sqlalchemy.orm import Session

from app.repositories.chunk_repository import keyword_rows
from app.utils.tokenizer import tokenize_chinese


def keyword_search(db: Session, query: str, document_ids: list[str], top_k: int) -> list[dict]:
    words = tokenize_chinese(query)
    if not document_ids or not words:
        return []
    rows = keyword_rows(db, document_ids)
    corpus = [tokenize_chinese(chunk.content) for chunk, _ in rows]
    if not any(corpus):
        return []
    scores = BM25Okapi(corpus).get_scores(words)
    terms = set(words)
    # 小语料中匹配词的 IDF 可能为零或负数，只保留实际命中词项的子块。
    matches = [i for i, tokens in enumerate(corpus) if terms.intersection(tokens)]
    matches.sort(key=lambda i: scores[i], reverse=True)
    hits = []
    for i in matches[:top_k]:
        chunk, filename = rows[i]
        hits.append({
            "chunk_id": chunk.id,
            "content": chunk.content,
            "metadata": {
                "document_id": chunk.document_id, "filename": filename,
                "section": chunk.section, "page": chunk.page, "parent_id": chunk.parent_id,
            },
            "score": float(scores[i]),
            "source": "bm25",
        })
    return hits
