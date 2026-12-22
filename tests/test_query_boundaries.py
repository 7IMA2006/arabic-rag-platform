import pytest
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient
from arabic_rag import store,pipeline,api,config


@pytest.mark.parametrize('vector',[[0.,0.],[True,0.],[10**1000,0.],[float('nan'),1.],[],None])
def test_bad_cosine_vectors_do_not_create_or_query(vector):
    c=QdrantClient(':memory:')
    with pytest.raises(ValueError):store.publish_snapshot(c,[dict(source='x',text='x',chunk_index=0)],[vector])
    assert not c.get_collections().collections
    with pytest.raises(ValueError):store.search(c,vector)
    c.close()


@pytest.mark.parametrize('question,k',[('',1),('  ',1),('ـًَُ',1),('text',True),('text',0),('text',21)])
def test_direct_invalid_query_does_not_open_store(monkeypatch,question,k):
    def fail():raise AssertionError('must validate before opening store')
    monkeypatch.setattr(store,'session',fail)
    with pytest.raises(ValueError):pipeline.ask(question,k)


def test_api_no_coercion_or_extra_fields(monkeypatch):
    monkeypatch.setenv('ARAG_API_KEY','test-only')
    c=TestClient(api.app,headers={'X-API-Key':'test-only'})
    for body in [dict(question='  '),dict(question='ـًَُ'),dict(question='text',top_k=True),dict(question='text',top_k='5'),dict(question='text',extra=1)]:
        assert c.post('/query',json=body).status_code==422
    monkeypatch.setenv('ARAG_API_KEY','non-ascii-\u00e9')
    assert c.get('/metrics').status_code==401


def test_query_before_any_index_returns_503_not_500(monkeypatch,tmp_path):
    # An unpublished index is a service state, not a server crash.
    monkeypatch.setenv('ARAG_API_KEY','test-only')
    monkeypatch.setattr(config,'QDRANT_PATH',str(tmp_path/'empty-index'))
    c=TestClient(api.app,headers={'X-API-Key':'test-only'},raise_server_exceptions=False)
    r=c.post('/query',json={'question':'ما عاصمة مصر؟'})
    assert r.status_code==503 and r.headers.get('Retry-After')=='1'
    assert c.get('/health').status_code==503
