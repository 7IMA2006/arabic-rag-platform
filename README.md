# Arabic RAG Platform

A local-first, open-source **retrieval-augmented generation** platform for Arabic documents.
Ask a question in Arabic, get an answer grounded in your own files, with citations to the exact source chunks.

Built as a hands-on GenAI engineering portfolio project by [Ebrahim Fathy](https://github.com/7IMA2006).

## Architecture

```
Arabic docs (.md/.txt)
        |
        v
  normalize + chunk          Arabic-aware chunking (alef unification,
        |                    diacritics stripping, sentence packing)
        v
  multilingual-e5-small      embeddings (free, runs locally)
        |
        v
  Qdrant (embedded mode)     vector store, no server required
        |
        +--> retrieve top-k chunks
                    |
                    v
        LLM provider (pluggable)
        echo (CI) | Groq free tier | Ollama local
                    |
                    v
        Arabic answer with [n] citations
                    |
                    v
        FastAPI: /health /ingest /query
```

## Stack (100% free)

| Piece | Tool |
| --- | --- |
| API | FastAPI + Uvicorn |
| Vector store | Qdrant (embedded local mode) |
| Embeddings | intfloat/multilingual-e5-small |
| LLM | Groq free tier, or Ollama (fully local), echo fallback for CI |
| Evaluation | offline retrieval eval (hit rate, MRR) - no API key needed |
| Packaging | Docker, docker compose, GitHub Actions CI |

## Quickstart

```bash
make setup     # install dependencies
make ingest    # index the sample Arabic documents
make serve     # API on http://localhost:8000 (docs at /docs)
```

```bash
curl -X POST localhost:8000/query \
  -H 'content-type: application/json' \
  -d '{"question": "ما عاصمة مصر؟"}'
```

## Use a real LLM (free)

```bash
export ARAG_LLM_PROVIDER=groq
export GROQ_API_KEY=gsk_...      # free key from console.groq.com
```

or fully local:

```bash
export ARAG_LLM_PROVIDER=ollama  # needs `ollama serve` with qwen2.5:3b
```

## Evaluation

```bash
make eval
```

Runs the committed eval set (`eval/eval_set.jsonl`) against the index and prints
hit rate and MRR. CI fails if hit rate drops below 0.60. See `make eval` for current metrics on the expanded development set.

## Design choices

- **Arabic-aware chunking**: unifies alef forms, strips tatweel/diacritics, splits on Arabic punctuation, uses character overlap, which can start mid-word.
- **Citations**: the system prompt requests `[n]` source markers, and every answer returns its retrieved chunks with scores.
- **Honest fallback**: the model is instructed to say "I don't know from the available sources" when retrieval misses.

## Roadmap

- [ ] Langfuse self-hosted tracing (observability)
- [ ] RAGAS answer-quality metrics on top of the retrieval eval
- [ ] Guardrails: prompt-injection filter, PII redaction
- [ ] Hybrid search (BM25 + vectors)
- [ ] Streaming responses

## License

MIT - see [LICENSE](LICENSE).

## Tested local generation and tracing

`ARAG_LLM_PROVIDER=transformers make serve` uses Qwen/Qwen2.5-0.5B-Instruct on CPU, without an API key. The model downloads on first use. An actual Arabic generation smoke test returned the capital of Egypt correctly. This small model is a baseline, not a guarantee of factual answers or citations. Groq/Ollama adapters are optional and were not exercised against live services.

Each query appends a trace ID, UTC time, provider, source filenames, similarity scores and latency to `.traces/requests.jsonl`. Full question/document text is deliberately omitted. This local trace sink is not a distributed observability service.

The retrieval suite now has 20 questions, still over only three authored sample documents. These are development checks, not an independent benchmark. Prompt injection defenses, access control and answer-faithfulness evaluation remain future work.

## API access and health

Set `ARAG_API_KEY` to a local secret before using `/query` or `/ingest`; send it in the `X-API-Key` header. These operations fail closed when the key is unset. Existing no-header examples require this header now. Bind to loopback. `/health` returns 503 if the index cannot be opened. Read `SECURITY.md` before enabling any remote access. API-key checks do not provide prompt-injection resistance or tenant isolation.
