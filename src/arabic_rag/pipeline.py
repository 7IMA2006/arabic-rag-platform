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
    from .chunking import normalize_arabic
    if not isinstance(question,str) or not 1<=len(question)<=4000 or not normalize_arabic(question):raise ValueError('question must contain nonblank normalized text, <=4000 characters')
    if type(top_k) is not int or not 1<=top_k<=20:raise ValueError('top_k must be integer 1..20')
    import time, uuid
    from .tracing import record
    started=time.monotonic()
    trace_id=str(uuid.uuid4())
    try:
        with store.session() as client:
            vector = embeddings.embed_query(question)
            contexts = store.search(client, vector, top_k=top_k)
        if config.LLM_PROVIDER == "extractive":
            from .extractive import quote
            answer, contexts = quote(question, contexts)
        else:
            answer = llm.generate(question, contexts) if contexts else "لا توجد مصادر مفهرسة بعد."
        record({'trace_id':trace_id,'provider':config.LLM_PROVIDER,'latency_ms':round((time.monotonic()-started)*1000),'sources':[c['source'] for c in contexts],'scores':[c['score'] for c in contexts],'snapshots':sorted({c.get('snapshot','unknown') for c in contexts}),'status':'ok'})
        return Answer(question=question, answer=answer, sources=contexts)
    except Exception as exc:
        record({'trace_id':trace_id,'status':'error','error_type':type(exc).__name__})
        raise
