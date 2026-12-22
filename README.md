# Arabic RAG Platform

A local-first, open-source **retrieval-augmented generation** platform for Arabic documents.
Ask a question in Arabic, get an answer grounded in your own files, with citations to the exact source chunks.

Built as a hands-on GenAI engineering portfolio project by [Ebrahim Fathy](https://github.com/7IMA2006).

The default answer mode is deliberately conservative: it returns **one exact source sentence** when every content word of the question appears in it, and otherwise says it does not know. It does not paraphrase and does not infer. Everything it can and cannot do is written down in [Limits](#limits-you-should-know).

## Architecture

```
Arabic docs (.md/.txt)
        |
        v
  normalize + chunk          Arabic-aware chunking (alef unification,
        |                    diacritics stripping, sentence packing)
        v
  multilingual-e5-small      embeddings (free, runs locally, commit-pinned)
        |
        v
  Qdrant (embedded mode)     versioned snapshot + alias, no server required
        |
        +--> retrieve top-k chunks
                    |
                    v
        LLM provider (pluggable)
        extractive (default) | echo (CI) | Groq free tier | Ollama local | local Qwen
                    |
                    v
        Arabic answer with [n] citations
                    |
                    v
        FastAPI: /health /ingest /query /metrics
```

## Stack (100% free)

| Piece | Tool |
| --- | --- |
| API | FastAPI + Uvicorn |
| Vector store | Qdrant (embedded local mode) |
| Embeddings | intfloat/multilingual-e5-small, pinned to a commit |
| Answer mode | exact-quote extractive by default; Groq free tier, Ollama, or local Qwen optional |
| Evaluation | offline retrieval eval (hit rate, MRR) - no API key needed |
| Packaging | Docker, docker compose, GitHub Actions CI |

## Try it

Four commands from a clean clone. Python 3.10+.

```bash
make setup                                  # install pinned dependencies
export ARAG_API_KEY=choose-a-local-secret   # /query and /ingest fail closed without it
make ingest                                 # index the three sample Arabic documents
make serve                                  # API on http://localhost:8000 (docs at /docs)
```

Then, in another shell:

```bash
curl -X POST localhost:8000/query \
  -H 'content-type: application/json' \
  -H "X-API-Key: $ARAG_API_KEY" \
  -d '{"question": "أين تقع شبه جزيرة سيناء؟"}'
```

Real response from the sample corpus:

```json
{"answer":"مقتطف مطابق، وليس استنتاجا مستقلا: «جمهورية مصر العربية دولة تقع في الركن الشمالي الشرقي من قارة أفريقيا، ولها امتداد آسيوي في شبه جزيرة سيناء.» [1]","sources":[...]}
```

The same endpoint answers `"كم يبلغ عدد سكان مصر؟"` with the population sentence, and answers
`"ما عاصمة مصر؟"` with **لا أعرف من المصادر المتاحة** even though the corpus says `عاصمتها القاهرة`:
the rule compares whole words, so it will not resolve `عاصمة` to the possessive `عاصمتها`.
That abstention is intentional and asserted in CI, not a silent failure.

Before anything is indexed, `/health` and `/query` both return **503** instead of a bare 500; `/query` also sends `Retry-After: 1`.

## Verified status

Run each of these yourself; the numbers below are what they print.

| Check | Command | Result |
| --- | --- | --- |
| Test suite | `make test` | 65 tests pass |
| Retrieval on the sample corpus | `make eval` | hit@5 1.00, MRR@5 1.00 over 20 authored questions and 3 sample documents |
| Span answering, external data | `eval/SPAN_BASELINE.md` | EM 39.85, F1 53.22 on all 921 Arabic TyDiQA-GoldP validation examples |
| Domain shift, negative result | `eval/DOMAIN_CHECK.md` | EM 1.46, F1 3.79 on 274 classical-Arabic QRCD pairs |

Read the third and fourth rows as measurements, not as quality claims: one is a single external
Wikipedia corpus, the other is a deliberately reported failure to transfer.

## Limits you should know

- **The retrieval numbers are a development check.** Twenty questions over three authored documents prove the pipeline is wired correctly, nothing about domain breadth.
- **The default answer mode is lexical, not semantic.** It matches whole words, abstains on no match, on competing passages, and on yes/no, causal and temporal questions. It cannot resolve Arabic morphology (`عاصمة` / `عاصمتها`) and it does not verify that a quoted sentence is true.
- **Generated answers are a smoke baseline.** The local Qwen 0.5B run in `eval/answer_quality.py` failed the negation and adversarial-context cases and did not reliably follow citation instructions. It is not fit for trusted factual answers.
- **No prompt-injection defense, no tenancy, no access control beyond one API key.** See [SECURITY.md](SECURITY.md).
- **One process only.** The embedded store takes an exclusive local path lock; competing access returns 503 rather than queuing. There is no throughput, availability or SLO guarantee.
- **Ingestion is snapshot-based.** A rebuild publishes a new versioned collection and switches the alias; old snapshots are retained for rollback and are never pruned automatically.

## Use a real LLM (free)

```bash
export ARAG_LLM_PROVIDER=groq
export GROQ_API_KEY=gsk_...      # free key from console.groq.com
```

or fully local:

```bash
export ARAG_LLM_PROVIDER=ollama  # needs `ollama serve` with qwen2.5:3b
```

Both adapters are optional and were not exercised against live services. The Groq/Ollama code paths
build the same grounded prompt; only the default extractive mode has published regression evidence.

## Evaluation

```bash
make eval
```

Runs the committed eval set (`eval/eval_set.jsonl`) against the index and prints hit rate and MRR.
CI fails if hit rate drops below 0.60.

## Design choices

- **Arabic-aware chunking**: unifies alef forms, strips tatweel/diacritics, splits on Arabic punctuation, uses character overlap, which can start mid-word.
- **Citations**: the system prompt requests `[n]` source markers, and every answer returns its retrieved chunks with scores.
- **Honest fallback**: the model is instructed to say "I don't know from the available sources" when retrieval misses.
- **Snapshot provenance**: every retrieved source carries the immutable snapshot name plus SHA-256 fingerprints of the document and the stored chunk, so a quote can be traced back to exact bytes.

## Roadmap

- [ ] Langfuse self-hosted tracing (observability)
- [ ] RAGAS answer-quality metrics on top of the retrieval eval
- [ ] Guardrails: prompt-injection filter, PII redaction
- [ ] Hybrid search (BM25 + vectors)
- [ ] Streaming responses

## Documentation

- [docs/REVISION_NOTES.md](docs/REVISION_NOTES.md) - the chronological, per-change notes behind every claim above, including the measured failures.
- [docs/adr/0001-cosine-and-offline-container.md](docs/adr/0001-cosine-and-offline-container.md) - decisions on cosine distance and the offline container.
- [SECURITY.md](SECURITY.md) - API-key model and what it does not protect.
- [eval/](eval/) - eval sets, baselines and the audit scripts that produced the numbers.

## License

MIT - see [LICENSE](LICENSE).
