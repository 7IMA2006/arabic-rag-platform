"""Authored-corpus real-embedding operational smoke; not QA benchmark."""
import json
from fastapi.testclient import TestClient
from arabic_rag import ingest,pipeline,store,config
from arabic_rag.api import app
c=TestClient(app,headers={'X-API-Key':'container-demo-only'})
assert c.get('/health').status_code==503
n=ingest.run();assert n>0
assert c.get('/health').status_code==200
# The default exact-token quote mode deliberately cannot resolve morphology
# from عاصمة to عاصمتها. Assert abstention, do not weaken the policy for CI.
abstain=c.post('/query',json={'question':'ما عاصمة مصر؟'})
assert abstain.status_code==200 and abstain.json()['sources']==[]
r=c.post('/query',json={'question':'القاهرة'})
assert r.status_code==200 and r.json()['sources']
for source in r.json()['sources']:
    assert 'snapshot' in source and 'chunk_sha256' in source
assert c.get('/metrics').status_code==200
print(json.dumps(dict(scope='authored sample real pinned embedding offline operational smoke, not independent QA evaluation',chunks=n,query_status=r.status_code,snapshot_provenance=True,conservative_abstention_checked=True)))
