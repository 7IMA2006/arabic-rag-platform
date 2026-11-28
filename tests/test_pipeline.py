import os

import pytest

from arabic_rag import config


@pytest.fixture(scope="session", autouse=True)
def isolated_store(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("qdrant")
    os.environ["ARAG_QDRANT_PATH"] = str(tmp / "db")
    os.environ["ARAG_LLM_PROVIDER"] = "echo"
    config.QDRANT_PATH = str(tmp / "db")
    config.LLM_PROVIDER = "echo"
    yield


def test_end_to_end_echo():
    from arabic_rag import ingest, pipeline

    n = ingest.run()
    assert n > 0

    result = pipeline.ask("ما عاصمة مصر؟")
    assert result.sources, "expected at least one retrieved source"
    assert "القاهرة" in result.sources[0]["text"] or "القاهرة" in result.answer


def test_empty_question_returns_sources_list():
    from arabic_rag import pipeline

    result = pipeline.ask("سؤال خارج نطاق المستندات تماما زورق طائرة؟")
    assert isinstance(result.sources, list)
