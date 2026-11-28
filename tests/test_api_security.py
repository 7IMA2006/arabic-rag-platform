from fastapi.testclient import TestClient
from arabic_rag import api

def test_operations_fail_closed_without_server_key(monkeypatch):
    monkeypatch.delenv('ARAG_API_KEY',raising=False)
    c=TestClient(api.app)
    assert c.post('/ingest').status_code==503
    assert c.post('/query',json={'question':'hello'}).status_code==503

def test_wrong_key_denied_before_pipeline(monkeypatch):
    monkeypatch.setenv('ARAG_API_KEY','test-only-not-a-real-secret')
    c=TestClient(api.app)
    assert c.post('/ingest',headers={'X-API-Key':'wrong'}).status_code==401

def test_authenticated_query_and_bounds(monkeypatch):
    from arabic_rag.pipeline import Answer
    monkeypatch.setenv('ARAG_API_KEY','test-only-not-a-real-secret')
    monkeypatch.setattr(api.pipeline,'ask',lambda question,top_k:Answer(question,'answer',[]))
    c=TestClient(api.app);headers={'X-API-Key':'test-only-not-a-real-secret'}
    assert c.post('/query',headers=headers,json={'question':'hello'}).json()['answer']=='answer'
    for body in [{'question':''},{'question':'x'*4001},{'question':'x','top_k':21}]:
        assert c.post('/query',headers=headers,json=body).status_code==422

def test_unavailable_index_health_fails(monkeypatch):
    def fail():raise RuntimeError('private internal error')
    monkeypatch.setattr(api.store,'get_client',fail)
    r=TestClient(api.app).get('/health')
    assert r.status_code==503
    assert 'private' not in r.text
