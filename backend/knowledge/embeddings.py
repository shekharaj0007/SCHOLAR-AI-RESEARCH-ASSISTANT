"""
Embedding generation with fastembed when available, TF-IDF-ish fallback otherwise.
"""
import hashlib
import math
import re
from collections import Counter

_embedder = None
_embedder_failed = False
DIM = 384


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _hash_embed(text: str, dim: int = DIM) -> list[float]:
    """Deterministic bag-of-hashes embedding — no ML deps required."""
    tokens = _tokenize(text)
    if not tokens:
        return [0.0] * dim
    vec = [0.0] * dim
    counts = Counter(tokens)
    for token, count in counts.items():
        h = int(hashlib.md5(token.encode()).hexdigest(), 16)
        idx = h % dim
        sign = 1.0 if (h >> 8) % 2 == 0 else -1.0
        vec[idx] += sign * (1.0 + math.log(count))
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def _get_fastembed():
    global _embedder, _embedder_failed
    if _embedder_failed:
        return None
    if _embedder is None:
        try:
            from fastembed import TextEmbedding

            _embedder = TextEmbedding(model_name="BAAI/bge-small-en-v1.5")
        except Exception:
            _embedder_failed = True
            return None
    return _embedder


def embed_texts(texts: list[str]) -> list[list[float]]:
    model = _get_fastembed()
    if model is not None:
        return [list(v) for v in model.embed(texts)]
    return [_hash_embed(t) for t in texts]


def embed_query(text: str) -> list[float]:
    return embed_texts([text])[0]
