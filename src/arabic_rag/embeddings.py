"""Embedding model wrapper (multilingual E5 by default).

E5 models expect "query: " / "passage: " prefixes for asymmetric retrieval.
"""
from __future__ import annotations

from functools import lru_cache

from . import config


@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(config.EMBEDDING_MODEL, revision=config.EMBEDDING_REVISION or None)


def embed_passages(texts: list[str]) -> list[list[float]]:
    return _model().encode(
        [f"passage: {t}" for t in texts], normalize_embeddings=True
    ).tolist()


def embed_query(text: str) -> list[float]:
    return _model().encode(f"query: {text}", normalize_embeddings=True).tolist()


def vector_size() -> int:
    return _model().get_sentence_embedding_dimension()
