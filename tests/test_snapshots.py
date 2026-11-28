import pytest
from qdrant_client import QdrantClient
from arabic_rag import store,config

def chunks(*texts):return [dict(text=t,source=str(i)+'.txt',chunk_index=0) for i,t in enumerate(texts)]

def test_update_delete_switch_and_restart(tmp_path,monkeypatch):
    monkeypatch.setattr(config,'COLLECTION','active')
    c=QdrantClient(path=str(tmp_path/'q'))
    first=store.publish_snapshot(c,chunks('old','deleted'),[[1.,0.],[0.,1.]])
    second=store.publish_snapshot(c,chunks('edited'),[[1.,0.]])
    assert store.count(c)==1
    results=store.search(c,[1.,0.])
    assert [r['text'] for r in results]==['edited']
    assert results[0]['snapshot']==second['collection']
    assert c.count(collection_name=first['collection']).count==2
    c.close();c=QdrantClient(path=str(tmp_path/'q'))
    assert store.count(c)==1
    assert c.get_aliases().aliases[0].collection_name==second['collection']
    c.close()

def test_failure_before_swap_preserves_old_snapshot(monkeypatch):
    c=QdrantClient(':memory:');store.publish_snapshot(c,chunks('old'),[[1.,0.]],alias='a')
    before={x.name for x in c.get_collections().collections}
    def fail(*a,**kw):raise RuntimeError('simulated write failure')
    monkeypatch.setattr(store,'upsert_chunks',fail)
    with pytest.raises(RuntimeError):store.publish_snapshot(c,chunks('new'),[[1.,0.]],alias='a')
    assert {x.name for x in c.get_collections().collections}==before
    assert c.query_points(collection_name='a',query=[1.,0.]).points[0].payload['text']=='old'
    c.close()

def test_legacy_and_empty_corpus_not_silently_replaced(monkeypatch):
    c=QdrantClient(':memory:');monkeypatch.setattr(config,'COLLECTION','legacy')
    store.ensure_collection(c,2)
    with pytest.raises(ValueError):store.publish_snapshot(c,chunks('x'),[[1.,0.]])
    with pytest.raises(ValueError):store.publish_snapshot(c,[],[],alias='fresh')
    assert {x.name for x in c.get_collections().collections}=={'legacy'}
    c.close()

def test_ambiguous_post_commit_error_never_deletes_active_candidate(monkeypatch):
    c=QdrantClient(':memory:')
    first=store.publish_snapshot(c,chunks('old'),[[1.,0.]],alias='a')
    original=c.update_collection_aliases
    def commit_then_fail(*a,**kw):
        original(*a,**kw)
        raise RuntimeError('simulated response loss after commit')
    monkeypatch.setattr(c,'update_collection_aliases',commit_then_fail)
    with pytest.raises(RuntimeError):store.publish_snapshot(c,chunks('new'),[[1.,0.]],alias='a')
    active=c.get_aliases().aliases[0].collection_name
    assert active!=first['collection']
    assert c.query_points(collection_name='a',query=[1.,0.]).points[0].payload['text']=='new'
    assert len(c.get_collections().collections)==2
    c.close()

@pytest.mark.parametrize('vectors',[[[1.,0.],[1.]],[[float('nan'),0.]],[[float('inf'),0.]]])
def test_bad_vectors_never_create_candidate(vectors):
    c=QdrantClient(':memory:')
    with pytest.raises(ValueError):store.publish_snapshot(c,chunks(*['x']*len(vectors)),vectors,alias='a')
    assert not c.get_collections().collections
    c.close()
