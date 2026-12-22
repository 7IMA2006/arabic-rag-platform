"""Local Qdrant vector store (embedded mode, no server needed)."""
from __future__ import annotations

import uuid
import math
import threading
from contextlib import contextmanager

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams, CreateAliasOperation, CreateAlias, DeleteAliasOperation, DeleteAlias

from . import config


def embedding_contract():
    # Explicit configuration identity, not proof of upstream weight immutability.
    return {"schema": 1, "model": config.EMBEDDING_MODEL,
            "revision": config.EMBEDDING_REVISION,
            "query_prefix": "query: ", "passage_prefix": "passage: ",
            "normalize_embeddings": True}


def get_client() -> QdrantClient:
    return QdrantClient(path=config.QDRANT_PATH)


class StoreBusy(RuntimeError):
    """The single local store is in use by another request."""


class IndexUnavailable(RuntimeError):
    """No published snapshot exists for the configured collection or alias."""


_session_lock = threading.Lock()


@contextmanager
def session():
    # Local Qdrant owns an exclusive path lock. Do not open competing clients.
    if not _session_lock.acquire(blocking=False):
        raise StoreBusy("Local index is busy; retry later")
    try:
        client = get_client()
        try:
            yield client
        finally:
            client.close()
    finally:
        _session_lock.release()


def ensure_collection(client: QdrantClient, vector_size: int) -> None:
    existing = {c.name for c in client.get_collections().collections}
    if config.COLLECTION not in existing:
        client.create_collection(
            collection_name=config.COLLECTION,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )


def upsert_chunks(client: QdrantClient, chunks: list[dict], vectors: list[list[float]], collection_name=None) -> int:
    if len(chunks)!=len(vectors):raise ValueError("one vector per chunk required")
    points = [
        PointStruct(
            id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{c['source']}:{c['chunk_index']}:{c['text']}")),
            vector=v,
            payload=c,
        )
        for c, v in zip(chunks, vectors)
    ]
    client.upsert(collection_name=collection_name or config.COLLECTION, points=points,wait=True)
    return len(points)


def validated_snapshot(client):
    aliases={a.alias_name:a.collection_name for a in client.get_aliases().aliases}
    snapshot=aliases.get(config.COLLECTION,config.COLLECTION)
    # Check existence before reading: the embedded client raises a bare ValueError
    # for an unknown collection, which callers cannot tell from a bad request.
    if snapshot not in {c.name for c in client.get_collections().collections}:
        raise IndexUnavailable('No published index for the configured collection')
    info=client.get_collection(snapshot)
    metadata=info.config.metadata or {}
    if metadata.get("embedding_contract") != embedding_contract():
        raise ValueError("Embedding configuration mismatch or missing metadata; rebuild the index")
    return snapshot,info


def validate_vector(vector):
    if not isinstance(vector,list) or not 1<=len(vector)<=10000:
        raise ValueError('vector must be a bounded nonempty list')
    if any(type(x) not in (int,float) or not -1e100<=x<=1e100 or not math.isfinite(x) for x in vector):
        raise ValueError('vector values must be bounded finite numbers')
    if not any(x!=0 for x in vector):raise ValueError('zero vector has no cosine direction')


def search(client: QdrantClient, vector: list[float], top_k: int = config.TOP_K) -> list[dict]:
    validate_vector(vector)
    if type(top_k) is not int or not 1<=top_k<=20:raise ValueError('top_k must be integer 1..20')
    snapshot,info=validated_snapshot(client)
    if info.config.params.vectors.size != len(vector):
        raise ValueError("Query vector dimension does not match snapshot")
    response = client.query_points(
        collection_name=snapshot, query=vector, limit=top_k
    )
    return [{**h.payload,"score":h.score,"snapshot":snapshot} for h in response.points]


def count(client: QdrantClient) -> int:
    snapshot,_=validated_snapshot(client)
    return client.count(collection_name=snapshot).count


def publish_snapshot(client,chunks,vectors,alias=None):
    """Build before swapping a local alias; retain previous collections for rollback."""
    alias=alias or config.COLLECTION
    if not chunks or len(chunks)!=len(vectors):raise ValueError('nonempty corpus and one vector per chunk required')
    for vector in vectors:validate_vector(vector)
    dimension=len(vectors[0])
    if not dimension or any(len(v)!=dimension or any(not math.isfinite(x) for x in v) for v in vectors):
        raise ValueError('vectors must have a common nonzero dimension and finite values')
    collections={c.name for c in client.get_collections().collections}
    if alias in collections:raise ValueError('Target is a legacy collection; choose a new ARAG_COLLECTION alias, do not delete it')
    name='snapshot_'+str(uuid.uuid4()).replace('-','')
    client.create_collection(collection_name=name,vectors_config=VectorParams(size=dimension,distance=Distance.COSINE),metadata={"embedding_contract": embedding_contract()})
    try:
        for start in range(0,len(chunks),128):
            upsert_chunks(client,chunks[start:start+128],vectors[start:start+128],collection_name=name)
        if client.count(collection_name=name,exact=True).count!=len(chunks):raise ValueError('snapshot count verification failed')
        # Resolve current alias before the commit boundary. No fallible cleanup after swap.
        exists=any(a.alias_name==alias for a in client.get_aliases().aliases)
        operations=([DeleteAliasOperation(delete_alias=DeleteAlias(alias_name=alias))] if exists else [])
        operations.append(CreateAliasOperation(create_alias=CreateAlias(alias_name=alias,collection_name=name)))
        client.update_collection_aliases(change_aliases_operations=operations)
    except BaseException:
        # Re-read before deleting: an ambiguous commit failure may have activated it.
        active={a.collection_name for a in client.get_aliases().aliases}
        if name not in active:client.delete_collection(collection_name=name)
        raise
    return {'collection':name,'alias':alias,'chunks':len(chunks)}
