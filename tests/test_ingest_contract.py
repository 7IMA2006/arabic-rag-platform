import pytest
from arabic_rag import ingest,config,store


def test_empty_ingest_does_not_open_store(tmp_path,monkeypatch):
    monkeypatch.setattr(config,'DOCS_DIR',tmp_path)
    def unexpected():raise AssertionError('must not open store')
    monkeypatch.setattr(store,'get_client',unexpected)
    assert ingest.run()==0


def test_failed_upsert_closes_client_and_preserves_relative_source(tmp_path,monkeypatch):
    (tmp_path/'sub').mkdir();(tmp_path/'sub/file.txt').write_text('نَصّ عَرَبي للاختبار')
    monkeypatch.setattr(config,'DOCS_DIR',tmp_path)
    class Client:
        closed=False
        def close(self):self.closed=True
    client=Client();monkeypatch.setattr(store,'get_client',lambda:client)
    monkeypatch.setattr(ingest.embeddings,'embed_passages',lambda chunks:[[1.0] for c in chunks])
    monkeypatch.setattr(store,'ensure_collection',lambda *a,**k:None)
    def fail(c,chunks,vectors):
        assert chunks[0]['source']=='sub/file.txt'
        assert chunks[0]['text']=='نَصّ عَرَبي للاختبار'
        import hashlib
        assert chunks[0]['document_sha256']==hashlib.sha256('نَصّ عَرَبي للاختبار'.encode()).hexdigest()
        raise RuntimeError('simulated failure')
    monkeypatch.setattr(store,'publish_snapshot',fail)
    with pytest.raises(RuntimeError):ingest.run()
    assert client.closed


def test_embedding_count_mismatch_fails_before_upsert():
    with pytest.raises(ValueError):store.upsert_chunks(None,[{}],[])
