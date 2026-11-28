from fastapi.testclient import TestClient
from arabic_rag import api
from arabic_rag.metrics import Metrics

def test_metrics_auth_and_no_private_labels(monkeypatch):
    monkeypatch.setenv('ARAG_API_KEY','test-only')
    monkeypatch.setattr(api,'metrics',Metrics())
    c=TestClient(api.app)
    assert c.get('/metrics').status_code==401
    c.get('/private-user-secret-path')
    r=c.get('/metrics',headers={'X-API-Key':'test-only'})
    assert r.status_code==200 and 'route="other"' in r.text
    assert 'private-user' not in r.text
    assert 'status="401"' in r.text
