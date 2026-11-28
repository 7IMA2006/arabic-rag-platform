"""Arabic-aware text chunking.

Arabic prose does not always use Latin punctuation, so we split on Arabic
sentence boundaries first (۔ ؟ ! . and newlines), then pack sentences into
chunks of at most `size` characters with `overlap` characters of carry-over
context.
"""
from __future__ import annotations

import re

_SENTENCE_SPLIT = re.compile(r"(?<=[\.!؟?\n])\s+")
_WHITESPACE = re.compile(r"\s+")


def normalize_arabic(text: str) -> str:
    """Light normalization: unify alef forms, strip tatweel and diacritics."""
    text = text.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
    text = text.replace("ى", "ي").replace("ـ", "")
    text = re.sub(r"[ً-ْٰ]", "", text)
    return _WHITESPACE.sub(" ", text).strip()


def split_sentences(text: str) -> list[str]:
    parts = _SENTENCE_SPLIT.split(text.strip())
    return [p.strip() for p in parts if p.strip()]


def chunk_text(text: str, size: int = 400, overlap: int = 80) -> list[str]:
    """Pack sentences into overlapping chunks without cutting words."""
    if size <= 0:
        raise ValueError("size must be positive")
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")

    chunks: list[str] = []
    current = ""
    for sentence in split_sentences(text):
        if len(sentence) > size:
            # very long sentence: hard-split on words
            words = sentence.split(" ")
            for word in words:
                if len(current) + len(word) + 1 > size:
                    if current:
                        chunks.append(current)
                        current = current[-overlap:] if overlap else ""
                current = (current + " " + word).strip()
            continue
        if len(current) + len(sentence) + 1 > size:
            chunks.append(current)
            current = (current[-overlap:] + " " + sentence).strip() if overlap else sentence
        else:
            current = (current + " " + sentence).strip()
    if current:
        chunks.append(current)
    return chunks
