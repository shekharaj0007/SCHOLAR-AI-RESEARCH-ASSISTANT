"""
Split paper text into overlapping chunks for retrieval.
"""
import re

DEFAULT_CHUNK_SIZE = 1200
DEFAULT_OVERLAP = 200


def chunk_text(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_OVERLAP,
) -> list[dict]:
    text = re.sub(r"\n{3,}", "\n\n", text.strip())
    if not text:
        return []

    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks = []
    current = ""
    idx = 0

    for para in paragraphs:
        if len(current) + len(para) + 2 <= chunk_size:
            current = f"{current}\n\n{para}".strip() if current else para
        else:
            if current:
                chunks.append({"index": idx, "text": current})
                idx += 1
                tail = current[-overlap:] if overlap else ""
                current = f"{tail}\n\n{para}".strip() if tail else para
            else:
                for i in range(0, len(para), chunk_size - overlap):
                    piece = para[i : i + chunk_size]
                    chunks.append({"index": idx, "text": piece})
                    idx += 1
                current = ""

    if current:
        chunks.append({"index": idx, "text": current})

    return chunks
