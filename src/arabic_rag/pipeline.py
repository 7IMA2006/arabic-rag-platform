"""The RAG pipeline: retrieve -> ground -> generate -> cite."""
from __future__ import annotations

from dataclasses import dataclass, field

from . import config, embeddings, llm, store


@dataclass
class Answer:
    question: str
    answer: str
    sources: list[dict] = field(default_factory=list)


def ask(question: str, top_k: int = config.TOP_K) -> Answer:
    client = store.get_client()
    vector = embeddings.embed_query(question)
    contexts = store.search(client, vector, top_k=top_k)
    if not contexts:
        return Answer(question=question, answer="لا توجد مصادر مفهرسة بعد.", sources=[])
    answer = llm.generate(question, contexts)
    return Answer(question=question, answer=answer, sources=contexts)
