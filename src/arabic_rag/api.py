"""FastAPI surface for the RAG platform."""
from __future__ import annotations

import os
import time
import secrets
from fastapi import FastAPI, Depends, Header, HTTPException, Request
from fastapi.responses import PlainTextResponse, JSONResponse
from .metrics import Metrics
from pydantic import Field
from pydantic import BaseModel,ConfigDict,field_validator

from . import config, ingest, pipeline, store

app = FastAPI(title="arabic-rag-platform", version="0.2.0")
metrics=Metrics()


@app.exception_handler(store.StoreBusy)
async def index_busy(request, exc):
    return JSONResponse(status_code=503, content={"detail": "Local index busy; retry later"}, headers={"Retry-After": "1"})


@app.exception_handler(store.IndexUnavailable)
async def index_unavailable(request, exc):
    return JSONResponse(status_code=503, content={"detail": "Index unavailable"}, headers={"Retry-After": "1"})

@app.middleware("http")
async def observe_http(request:Request,call_next):
    started=time.monotonic();status=500
    # Bound labels; arbitrary requested URLs never become metric labels.
    route=request.url.path if request.url.path in {'/health','/query','/ingest','/metrics'} else 'other'
    try:
        response=await call_next(request);status=response.status_code;return response
    finally:
        metrics.observe(route,status,time.monotonic()-started)



class QueryRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    question: str = Field(min_length=1, max_length=4000)
    top_k: int = __import__("pydantic").Field(default=config.TOP_K, ge=1, le=20, strict=True)

    @field_validator('question')
    @classmethod
    def nonblank(cls,value):
        from .chunking import normalize_arabic
        if not normalize_arabic(value):raise ValueError('question must contain nonblank normalized text')
        return value


class QueryResponse(BaseModel):
    answer: str
    sources: list[dict]


def authorize(x_api_key: str | None = Header(default=None)):
    expected = os.environ.get("ARAG_API_KEY", "")
    if not expected:
        raise HTTPException(503, "Set ARAG_API_KEY before enabling API operations")
    if not x_api_key or not secrets.compare_digest(x_api_key.encode('utf-8'), expected.encode('utf-8')):
        raise HTTPException(401, "Invalid API key")


@app.get("/health")
def health() -> dict:
    try:
        with store.session() as client:
            docs = store.count(client)
    except Exception:
        raise HTTPException(503, "Index unavailable")
    return {"status": "ok", "indexed_chunks": docs, "llm_provider": config.LLM_PROVIDER}


@app.post("/ingest", dependencies=[Depends(authorize)])
def ingest_docs() -> dict:
    n = ingest.run()
    return {"indexed": n}


@app.post("/query", response_model=QueryResponse, dependencies=[Depends(authorize)])
def query(req: QueryRequest) -> QueryResponse:
    result = pipeline.ask(req.question, top_k=req.top_k)
    return QueryResponse(answer=result.answer, sources=result.sources)


@app.get('/metrics',dependencies=[Depends(authorize)],response_class=PlainTextResponse)
def operational_metrics():
    return metrics.render()
