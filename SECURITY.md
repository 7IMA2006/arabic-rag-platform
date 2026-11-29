# Security model

Experimental single-operator service. Do not expose it directly to the internet.

`/query` and `/ingest` now require `X-API-Key` matching `ARAG_API_KEY`. Unset server key fails closed with 503; invalid/missing client key returns 401. Set a generated secret in your local environment, never commit it. Health does not require a key and reveals provider/chunk count only. Health returns 503 when the index is unavailable, not a false success.

Questions are bounded to 1..4000 characters; top_k is 1..20. These are request validation, not a complete resource-exhaustion defense. Use a TLS reverse proxy, body-size limit, rate limits and monitoring before any network deployment. There is no per-user isolation, authorization hierarchy, billing limit or distributed concurrency control. Embedded Qdrant is a local deployment choice, not a multiprocess service.

Retrieved documents are untrusted text. This project does NOT prove prompt-injection resistance. Do not connect tools, credentials, write actions or private data to model output. Citation presence is not proof of factual correctness. The local model and optional external providers can hallucinate. External providers receive question and context when enabled; select them only with appropriate data permission.

Ingestion reads the configured local documents directory, not an arbitrary request path. Operators must control that directory. JSONL traces omit full question/document text but source names and exception types can still be sensitive. Protect the trace file and implement retention for your use case.

Send security reports through a GitHub issue without credentials, private documents or exploit details. No security audit or compliance certification is claimed.

## Operational 0.2

Queries reject normalized blank content, unexpected fields and coercible bool/string top_k before embedding. Store rejects zero-direction and invalid cosine vectors before collection creation/query. Configured Unicode-key mismatches compare UTF-8 bytes and return unauthorized, not a server exception. These are contracts, not a hostile-input sandbox or network-hardening certificate; JSON body/concurrency/slow-client limits still require server/proxy work.

Image caches pinned E5 weights but not an index, runs nonroot and uses explicit runtime ingest. CI disables runtime network and makes root filesystem read-only while testing authored corpus ingestion/query/provenance. No external benchmark source is bundled. Mutable base/dependency ranges and model download supply chain remain maintenance/review obligations; no clean vulnerability audit or independent production approval is implied.
