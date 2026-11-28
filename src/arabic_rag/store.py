"""Local Qdrant vector store (embedded mode, no server needed)."""
from __future__ import annotations

import uuid

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from . import config


def get_client() -> QdrantClient:
    return QdrantClient(path=config.QDRANT_PATH)


def ensure_collection(client: QdrantClient, vector_size: int) -> None:
    existing = {c.name for c in client.get_collections().collections}
    if config.COLLECTION not in existing:
        client.create_collection(
            collection_name=config.COLLECTION,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )


def upsert_chunks(client: QdrantClient, chunks: list[dict], vectors: list[list[float]]) -> int:
    if len(chunks)!=len(vectors):raise ValueError("one vector per chunk required")
    points = [
        PointStruct(
            id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{c['source']}:{c['chunk_index']}:{c['text']}")),
            vector=v,
            payload=c,
        )
        for c, v in zip(chunks, vectors)
    ]
    client.upsert(collection_name=config.COLLECTION, points=points)
    return len(points)


def search(client: QdrantClient, vector: list[float], top_k: int = config.TOP_K) -> list[dict]:
    response = client.query_points(
        collection_name=config.COLLECTION, query=vector, limit=top_k
    )
    return [{"score": h.score, **h.payload} for h in response.points]


def count(client: QdrantClient) -> int:
    return client.count(collection_name=config.COLLECTION).count
