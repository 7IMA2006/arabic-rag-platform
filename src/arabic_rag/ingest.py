"""Index every .md/.txt document under the docs directory."""
from __future__ import annotations

import argparse

from . import chunking, config, embeddings, store


def iter_documents():
    for path in sorted(config.DOCS_DIR.rglob("*")):
        if path.suffix.lower() in {".md", ".txt"} and path.is_file():
            yield path, path.read_text(encoding="utf-8")


def run() -> int:
    chunks: list[dict] = []
    for path, text in iter_documents():
        normalized = chunking.normalize_arabic(text)
        for i, chunk in enumerate(
            chunking.chunk_text(normalized, size=config.CHUNK_SIZE, overlap=config.CHUNK_OVERLAP)
        ):
            chunks.append({"text": chunk, "source": path.relative_to(config.DOCS_DIR).as_posix(), "chunk_index": i})

    if not chunks:
        print(f"no documents found under {config.DOCS_DIR}")
        return 0

    vectors = embeddings.embed_passages([c["text"] for c in chunks])
    client=store.get_client()
    try:
        snapshot=store.publish_snapshot(client,chunks,vectors)
        print(f"published {snapshot['chunks']} chunks via alias {snapshot['alias']}")
        return snapshot['chunks']
    finally:
        client.close()


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    run()
