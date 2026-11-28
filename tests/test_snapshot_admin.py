import pytest
from qdrant_client import QdrantClient
from arabic_rag import store,config,snapshots


def publish(c,text):
    return store.publish_snapshot(c,[dict(text=text,source='a',chunk_index=0)],[[1.,0.]])['collection']


def test_rollback_reopen_and_inventory(tmp_path,monkeypatch):
    monkeypatch.setattr(config,'COLLECTION','active')
    path=str(tmp_path/'q');c=QdrantClient(path=path)
    old=publish(c,'old');new=publish(c,'new')
    assert snapshots.activate(c,old)==dict(previous=new,active=old,changed=True)
    assert not snapshots.activate(c,old)['changed']
    c.close();c=QdrantClient(path=path)
    assert store.search(c,[1.,0.])[0]['text']=='old'
    rows=snapshots.inventory(c)
    assert len(rows)==2 and all(r['compatible'] and r['chunks']==1 for r in rows)
    assert next(r for r in rows if r['collection']==old)['aliases']==['active']
    assert c.count(collection_name=new).count==1
    c.close()


def test_incompatible_or_missing_target_preserves_active(monkeypatch):
    monkeypatch.setattr(config,'COLLECTION','active')
    c=QdrantClient(':memory:');old=publish(c,'old')
    for name in ['active','snapshot_missing']:
        with pytest.raises(ValueError):snapshots.activate(c,name)
    monkeypatch.setattr(config,'EMBEDDING_MODEL','changed')
    with pytest.raises(ValueError,match='Incompatible'):snapshots.activate(c,old)
    assert c.get_aliases().aliases[0].collection_name==old
    c.close()


def test_ambiguous_rollback_never_deletes_either_snapshot(monkeypatch):
    monkeypatch.setattr(config,'COLLECTION','active')
    c=QdrantClient(':memory:');old=publish(c,'old');new=publish(c,'new')
    original=c.update_collection_aliases
    def ambiguous(**kwargs):
        original(**kwargs)
        raise RuntimeError('response lost')
    monkeypatch.setattr(c,'update_collection_aliases',ambiguous)
    with pytest.raises(RuntimeError):snapshots.activate(c,old)
    assert c.get_aliases().aliases[0].collection_name==old
    assert {r['collection'] for r in snapshots.inventory(c)}=={old,new}
    c.close()
