"""FastAPI surface for the RAG platform."""
from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel

from . import config, ingest, pipeline, store

app = FastAPI(title="arabic-rag-platform", version="0.1.0")


class QueryRequest(BaseModel):
    question: str
    top_k: int = config.TOP_K


class QueryResponse(BaseModel):
    answer: str
    sources: list[dict]


@app.get("/health")
def health() -> dict:
    try:
        docs = store.count(store.get_client())
    except Exception:
        docs = 0
    return {"status": "ok", "indexed_chunks": docs, "llm_provider": config.LLM_PROVIDER}


@app.post("/ingest")
def ingest_docs() -> dict:
    n = ingest.run()
    return {"indexed": n}


@app.post("/query", response_model=QueryResponse)
def query(req: QueryRequest) -> QueryResponse:
    result = pipeline.ask(req.question, top_k=req.top_k)
    return QueryResponse(answer=result.answer, sources=result.sources)
