# ADR 0001: valid retrieval inputs and explicit offline runtime

Status: accepted, operational release 0.2.

Decision: validate normalized nonblank questions and exact integer top_k before opening the local store or embedding. Reject unknown request fields and bool/string coercion of top_k. Reject zero cosine vectors, bool, nonfinite and out-of-range values before collection creation/query. A zero vector has no cosine direction; silently accepting it produces meaningless retrieval. These are deliberate contract tightenings.

Container: cache commit-pinned E5 weights at build but do not index at build. Run nonroot with explicit runtime ingestion, offline weights, writable index only under /tmp by default. CI runs an authored-corpus actual-embedding smoke with network disabled and root filesystem read-only: unhealthy empty store, ingest, healthy, query/provenance/metrics. Normal serving still requires API key. Ephemeral index disappears unless operator supplies persistent storage. No customer/external benchmark corpus is packaged.

Limits: same-host local Qdrant has one active session; concurrent access can return503. Snapshot metadata proves configured identity, not signed weight provenance. Mutable image/dependency ranges are not hermetic. This adds no independent human or business-domain answer-quality validation. Real cross-dataset results and failures remain stated. A passing smoke does not certify production safety or general factual correctness.

Hosted first container smoke correctly abstained on the capital question: exact-token quote mode does not infer that عاصمتها matches عاصمة. The smoke now checks that abstention plus a literal Cairo quote/provenance query. Policy was not relaxed to make CI green; this documents a real coverage limitation.
