# Arabic RAG Platform

A production-shaped, open-source **retrieval-augmented generation** platform for Arabic documents.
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
hit rate and MRR. CI fails if hit rate drops below 0.60. Current sample index: **hit_rate@5 = 1.00, MRR@5 = 1.00**.

## Design choices

- **Arabic-aware chunking**: unifies alef forms, strips tatweel/diacritics, splits on Arabic punctuation, never cuts words.
- **Citations**: the system prompt forces `[n]` source markers, and every answer returns its retrieved chunks with scores.
- **Honest fallback**: the model is instructed to say "I don't know from the available sources" when retrieval misses.

## Roadmap

- [ ] Langfuse self-hosted tracing (observability)
- [ ] RAGAS answer-quality metrics on top of the retrieval eval
- [ ] Guardrails: prompt-injection filter, PII redaction
- [ ] Hybrid search (BM25 + vectors)
- [ ] Streaming responses

## License

MIT - see [LICENSE](LICENSE).
