import json
import pytest
from arabic_rag.tracing import record


def test_trace_file_private_and_parseable(tmp_path,monkeypatch):
    path=tmp_path/'trace.jsonl';monkeypatch.setenv('ARAG_TRACE_PATH',str(path))
    assert record({'status':'ok','trace_id':'test'})
    assert json.loads(path.read_text())['trace_id']=='test'
    assert path.stat().st_mode&0o777==0o600


def test_trace_failure_does_not_break_request_or_leak_path(tmp_path,monkeypatch):
    path=tmp_path/'private-path';path.mkdir();monkeypatch.setenv('ARAG_TRACE_PATH',str(path))
    with pytest.warns(RuntimeWarning) as caught:assert not record({'status':'ok'})
    assert 'private-path' not in str(caught[0].message)
