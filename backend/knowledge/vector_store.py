"""
SQLite-backed chunk store with vector similarity search.
"""
import json
import math
import uuid

from knowledge.chunker import chunk_text
from knowledge.embeddings import embed_texts, embed_query
import storage


def _cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def index_paper(paper_id: str, full_text: str) -> dict:
    storage.delete_chunks(paper_id)
    chunks = chunk_text(full_text)
    if not chunks:
        return {"paper_id": paper_id, "chunk_count": 0}

    texts = [c["text"] for c in chunks]
    embeddings = embed_texts(texts)
    for chunk, emb in zip(chunks, embeddings):
        storage.save_chunk(
            chunk_id=str(uuid.uuid4()),
            paper_id=paper_id,
            chunk_index=chunk["index"],
            text=chunk["text"],
            embedding=json.dumps(emb),
        )
    storage.mark_paper_indexed(paper_id, len(chunks))
    return {"paper_id": paper_id, "chunk_count": len(chunks)}


def retrieve(paper_id: str | None, query: str, top_k: int = 6) -> list[dict]:
    query_emb = embed_query(query)
    rows = storage.get_all_chunks(paper_id)
    scored = []
    for row in rows:
        emb = json.loads(row["embedding"])
        score = _cosine(query_emb, emb)
        scored.append({**row, "score": score})
    scored.sort(key=lambda x: x["score"], reverse=True)
    return [
        {"text": r["text"], "score": r["score"], "paper_id": r["paper_id"], "chunk_index": r["chunk_index"]}
        for r in scored[:top_k]
    ]


def retrieve_corpus(query: str, top_k: int = 8) -> list[dict]:
    return retrieve(None, query, top_k)
