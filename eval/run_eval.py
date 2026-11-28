"""Offline retrieval evaluation: hit rate and MRR against the eval set.

Runs without any LLM key, so it works in CI.
"""
from __future__ import annotations

import json
from pathlib import Path

from arabic_rag import config, embeddings, store


def main() -> None:
    eval_path = Path(__file__).parent / "eval_set.jsonl"
    rows = [json.loads(line) for line in eval_path.read_text(encoding="utf-8").splitlines() if line.strip()]

    client = store.get_client()
    hits = 0
    rr_total = 0.0
    for row in rows:
        vector = embeddings.embed_query(row["question"])
        results = store.search(client, vector, top_k=config.TOP_K)
        rank = next(
            (i + 1 for i, r in enumerate(results) if r["source"] == row["expected_source"]),
            None,
        )
        if rank:
            hits += 1
            rr_total += 1.0 / rank
        print(f"Q: {row['question']!r:40} -> rank {rank or 'miss'}")

    n = len(rows)
    print(f"\nhit_rate@{config.TOP_K}: {hits / n:.2f}")
    print(f"MRR@{config.TOP_K}:      {rr_total / n:.2f}")
    if hits / n < 0.6:
        raise SystemExit("retrieval quality below threshold (0.60)")


if __name__ == "__main__":
    main()
