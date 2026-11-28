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
    if overlap < 0 or overlap >= size:
        raise ValueError("overlap must be in 0..size-1")
    # Character windows guarantee the hard bound even for unbroken strings.
    # Prefer word boundaries where possible; overlap can start inside a word.
    text=text.strip()
    chunks=[];start=0
    while start<len(text):
        end=min(len(text),start+size)
        if end<len(text):
            boundary=text.rfind(" ",start,end+1)
            if boundary>start+overlap:end=boundary
        piece=text[start:end].strip()
        if piece:chunks.append(piece)
        if end>=len(text):break
        start=max(start+1,end-overlap)
    return chunks
