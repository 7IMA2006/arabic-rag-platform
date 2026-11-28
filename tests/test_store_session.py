from concurrent.futures import ThreadPoolExecutor
import pytest
from fastapi.testclient import TestClient
from arabic_rag import store,api


def test_concurrent_local_client_rejected_then_released(tmp_path,monkeypatch):
    from arabic_rag import config
    monkeypatch.setattr(config,'QDRANT_PATH',str(tmp_path/'q'))
    def competing_request():
        with pytest.raises(store.StoreBusy):
            with store.session():pass
    with store.session() as c:
        assert c.get_collections().collections==[]
        with ThreadPoolExecutor(1) as pool:pool.submit(competing_request).result()
    with store.session() as c:assert c.get_collections().collections==[]


def test_open_failure_releases_lock(monkeypatch):
    def fail():raise RuntimeError('open failure')
    monkeypatch.setattr(store,'get_client',fail)
    for _ in range(2):
        with pytest.raises(RuntimeError,match='open failure'):
            with store.session():pass


def test_query_busy_is_503_not_unhandled_exception(monkeypatch):
    monkeypatch.setenv('ARAG_API_KEY','test-key')
    def busy(*args,**kwargs):raise store.StoreBusy('private message')
    monkeypatch.setattr(api.pipeline,'ask',busy)
    r=TestClient(api.app).post('/query',headers={'X-API-Key':'test-key'},json={'question':'hello'})
    assert r.status_code==503
    assert r.headers['Retry-After']=='1'
    assert 'private message' not in r.text


def test_real_busy_session_blocks_api_without_second_client(tmp_path,monkeypatch):
    from arabic_rag import config
    monkeypatch.setattr(config,'QDRANT_PATH',str(tmp_path/'q'))
    monkeypatch.setenv('ARAG_API_KEY','test-key')
    with store.session():
        c=TestClient(api.app)
        assert c.get('/health').status_code==503
        r=c.post('/query',headers={'X-API-Key':'test-key'},json={'question':'hello'})
        assert r.status_code==503
        assert r.headers['Retry-After']=='1'
    with store.session():pass


def test_body_failure_closes_client_and_releases_lock(tmp_path,monkeypatch):
    from arabic_rag import config
    monkeypatch.setattr(config,'QDRANT_PATH',str(tmp_path/'q'))
    with pytest.raises(RuntimeError,match='body failure'):
        with store.session():raise RuntimeError('body failure')
    with store.session():pass
