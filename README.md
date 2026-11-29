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

## Measured answer-quality limitations

`PYTHONPATH=src python eval/answer_quality.py` runs eight fixed-context Arabic generation diagnostics with the actual local Qwen 0.5B model. This isolates generation from retrieval. Raw outputs are committed in `evidence/answer-quality.json`, including wrong answers. The model failed the negation case by saying a closed center was open, and failed the adversarial-context case. It did not reliably follow citation instructions. Therefore the local generator is a smoke-test baseline, **not ready for trusted factual answers**. Do not treat retrieval hit rate as answer correctness. The diagnostic set is authored, tiny and not an independent benchmark. Substring matching and citation presence are weak checks, not human truth judgments. Larger licensed-context, blind human-reviewed evaluation remains required.

The local model now loads once per process rather than once per request. This improves repeated-call startup cost but does not solve model quality, concurrency or memory limits.

## Safer default: exact quotes, not generated answers

The default provider is now `extractive`. It does not call an LLM. It returns one exact source sentence only when all non-stopword question tokens match it, labels it explicitly as a quote, and supplies the selected source. It abstains on no match, competing passages, yes/no questions, causal questions and temporal questions. Regression tests cover the observed negation, missing-answer and adversarial-text cases. This intentionally sacrifices recall. It is lexical matching, NOT semantic verification, calibrated confidence or proof of prompt-injection resistance. An exact quote can still contain a false or malicious statement. Inspect sources. Other providers require explicit `ARAG_LLM_PROVIDER` selection; local Qwen remains unfit for trusted answers based on the published diagnostic run.

## External quote audit

`eval/tydiqa_quote_audit.py` audits the frozen quote rule against all Arabic examples in the external **TyDiQA-GoldP validation** split. See `evidence/tydiqa-quote-audit.json` and `eval/DATA_SOURCES.md`. This is a coverage/reference-containment audit on supplied gold passages, NOT official answer-span EM/F1, retrieval evaluation, human factuality review or calibrated refusal testing. No dataset text is redistributed. The deliberately conservative rule loses substantial recall; abstaining on an answerable example is a limitation, not a success.

## Span-answer experiment and operational metrics

A pinned multilingual span model was evaluated offline on a deterministic 100-question Arabic **TyDiQA-GoldP** subset with the upstream-recommended SQuAD v1.1 scorer: EM 42.0, token F1 55.84558. This is not the official TyDiQA baseline implementation, not the full set, and not a promoted serving model. See `eval/SPAN_BASELINE.md` for decoder, licenses, dependencies, latency and limits.

Authenticated `/metrics` now exposes per-process HTTP request/status counts and accumulated duration in Prometheus text format. Labels are restricted to known routes plus `other`, never question text or arbitrary URL paths. Counters reset on restart and are not aggregated across workers. No histograms, persistent metrics backend, alerts or production SLO are configured. Use a local collector and protect this endpoint like the API.

### Full span evaluation update

All **921 Arabic TyDiQA-GoldP validation** examples now score EM **39.84799**, F1 **53.22388** with the unchanged model/decoder and upstream scorer. Six pure decoder regression tests are included; 24 repository tests pass. An exploratory 200-ID XQuAD Arabic subset scores EM **37.5**, F1 **48.03392**. It is a second Wikipedia corpus, not genuine cross-domain or contamination-free validation. Do not describe these as production quality. Details and attribution are in `eval/SPAN_BASELINE.md`; full-set and partial-set evidence are separate directories. Nothing promoted to serving.

## Ingestion edge-case fixes

Hard chunk size now holds for long unbroken strings and invalid negative overlap is rejected. Chunk windows prefer whitespace boundaries, but overlap may start inside a word; this is documented behavior, not perfect linguistic segmentation. Empty ingestion no longer opens/locks embedded Qdrant, and failures during writes close the client. Source identifiers use relative paths rather than basenames to avoid collisions between subfolders. Point IDs include full chunk content rather than its first 64 characters, and vector/chunk count mismatch fails before a silently truncated zip. 29 local tests pass.

This changes chunking/point identity: rebuild the local collection in a fresh `ARAG_QDRANT_PATH` before comparing retrieval metrics. Old indexed chunks are NOT automatically removed when a document changes or disappears. Ingestion is not an atomic corpus swap and can leave stale records; do not claim update/delete correctness. Earlier retrieval diagnostics used the previous chunking/index and were not rerun as a benchmark for this revision. Full snapshot indexing remains a gate.

## Corpus snapshot publication and migration

Default collection target is now the alias `docs_active`. Ingestion creates a fresh versioned collection, writes all chunks, verifies exact count, then switches the alias in one alias operation batch. Edited/deleted documents disappear from the active corpus rather than accumulating stale chunks. Tests verify actual embedded Qdrant alias swaps, reopen persistence, failure before commit and old-collection retention. The previous collection is retained for rollback, not automatically deleted.

**Migration:** an existing concrete `docs` collection is not removed or silently converted. Use default `docs_active` (or a new `ARAG_COLLECTION` name) and rebuild. Explicitly targeting a concrete collection fails with a migration error. Query and ingestion must use the same alias. Empty ingestion is a no-op preserving the active corpus, not a request to erase everything. There is no automatic pruning; retained snapshots consume disk. The old upsert helper remains a low-level API and is not used by the full-ingestion path.

This is tested for one local embedded client, not remote Qdrant multi-publisher operation or physical crash durability. The installed client's alias implementation copies metadata before a local atomic rename, but no fsync/power-loss guarantee is claimed. A failure after alias activation can be ambiguous; cleanup checks live alias targets before deleting a candidate. Concurrent API operations can still hit embedded-store lock restrictions. Do not run multiple embedded worker processes against one path.

Fresh-index verification after this change: the 20-question authored retrieval development suite again measured hit@5=1.00 and MRR@5=1.00 over three small authored documents. This is still not answer-quality, domain breadth or production evidence. 32 local tests pass.

Snapshot failure regressions also simulate a lost response after successful alias activation. The operation reports an error rather than pretending certainty, but cleanup never deletes the now-active collection. Retrying creates a new complete snapshot, not a partial update. Malformed/nonfinite vectors fail before candidate creation. 36 local tests pass. Operators should inspect active alias state after ambiguous publication errors.

Qdrant dependency floor is now 1.20, matching the embedded alias failure/persistence behavior tested here, rather than implying compatibility with untested 1.9 releases. JSONL traces use mode 0600 on new files, and telemetry-write failures warn without leaking paths or turning a successful answer into a failed request. Existing file permissions/retention still require operator management. 38 local tests pass.

### Genuine domain shift check, negative result

The unchanged span baseline was privately tested on all 274 original QRCD v1.1 holdout question-passage pairs in classical religious Arabic. Generic SQuAD scoring measured EM 1.45985/F1 3.79469 with 250 empty outputs. This is **not official QRCD scoring**, and the restrictive dataset terms are not the code license. No dataset/adapted data or answer text is redistributed. `eval/DOMAIN_CHECK.md` records source revision, checksum, rights distinction and screened alternatives. This demonstrates poor transfer, not general-domain readiness; human-reviewed business-domain validation is still unresolved. Nothing promoted to serving.

Quote fidelity correction: full ingestion now stores the original chunk text instead of normalized Arabic text, so quoted diacritics/alef forms are not silently rewritten before display. Lexical matching still normalizes its comparison keys only. Rebuild into a fresh snapshot to apply this; earlier existing snapshots contain normalized text. This does not add character-offset provenance to arbitrary files or prove a quote's truth.

Retrieved sources now identify the immutable snapshot used for the query, plus SHA-256 fingerprints of the original document and stored chunk. Query resolves an alias once and reads that physical collection, so provenance is not mixed if the alias changes around a query. Traces record snapshot IDs, not full document content. Hashes identify bytes, not author authenticity or factual correctness. Retention remains manual, so the physical snapshot must be kept if later reproducibility matters.

Snapshot metadata now binds model ID, configured revision, query/passage prefixes and embedding normalization. Queries reject missing/mismatched metadata, including a same-dimensional model change; rebuild older snapshots. The default E5 model is pinned to commit `614241f622f53c4eeff9890bdc4f31cfecc418b3` (verified from its primary Hugging Face API). Custom model IDs default to an empty revision; set `ARAG_EMBEDDING_REVISION` to their immutable commit for reproducibility. An explicitly empty revision follows a mutable default branch: matching configuration is not proof of identical upstream weights. Health also rejects a mismatched index rather than reporting it ready. Local model directories can also change in place. A restart is required after changing embedding settings because the model is cached. This check prevents known configuration mismatch, not malicious collection metadata or upstream supply-chain changes.

Embedded-store requests use a process-local, non-waiting session guard: competing query/ingest store access returns HTTP 503 with `Retry-After: 1`, rather than opening a second client against Qdrant's exclusive local path lock. Health is 503 while the store is occupied. The guard is released and the client closed after open/body failures. Generation happens after the store session closes. This is backpressure, not a queue or throughput guarantee. Run **one API worker/process**, and stop the API before running CLI ingestion/evaluation; the guard does not coordinate separate processes. Direct low-level client calls also bypass it. Use a separately designed server deployment for multiworker traffic, not this embedded configuration.

### Offline snapshot rollback drill

Stop the API and all other clients first. Keep the same embedding model/revision settings as ingestion.

```bash
PYTHONPATH=src python -m arabic_rag.snapshots list
PYTHONPATH=src python -m arabic_rag.snapshots activate snapshot_EXACT_NAME_FROM_LIST
PYTHONPATH=src python -m arabic_rag.snapshots list
```

Activation checks the retained physical collection exists, is nonempty and has the current embedding contract. It switches only the configured alias, preserves both versions, verifies the active target and is idempotent. The list reports chunk counts, aliases and configuration compatibility. A lost commit response can mean activation succeeded: inspect the list before retry, never delete a candidate to recover. This is explicit operator rollback, not automatic content-quality approval or an on-disk backup. Reinstating an old snapshot can restore deleted/private text to query results; check its intended audience before restarting the API. No pruning command is provided.

## Operational release 0.2

Question/top_k contracts now validate before embedding/store access; normalized blanks, unknown fields and bool/string top_k fail explicitly. Invalid/zero cosine vectors fail before snapshot creation/query. Tests cover these failures and Unicode-key mismatch handling. See [ADR](docs/adr/0001-cosine-and-offline-container.md) and SECURITY.md.

Container now caches commit-pinned E5 weights at build, not an index, runs nonroot and uses explicit runtime ingestion. Default index is ephemeral `/tmp/qdrant`; configure persistent storage deliberately. Set `ARAG_API_KEY`, then call protected `/ingest` before queries. Hosted CI separately builds the image and runs actual authored-corpus embedding/ingest/query/provenance/metrics with runtime network disabled and root filesystem read-only. No local Docker daemon was available. It is an operational smoke, not independent QA quality, a hermetic build or production certification. No external benchmark documents are copied into the image.
