"""FastAPI surface for the RAG platform."""
from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel

from . import config, ingest, pipeline, store

app = FastAPI(title="arabic-rag-platform", version="0.1.0")


class QueryRequest(BaseModel):
    question: str
    top_k: int = __import__("pydantic").Field(default=config.TOP_K, ge=1, le=20)


class QueryResponse(BaseModel):
    answer: str
    sources: list[dict]


@app.get("/health")
def health() -> dict:
    try:
        client = store.get_client()
        try:
            docs = store.count(client)
        finally:
            client.close()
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
