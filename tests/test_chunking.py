from arabic_rag.chunking import chunk_text, normalize_arabic, split_sentences


def test_normalize_arabic_unifies_alef():
    assert normalize_arabic("أحمد إبراهيم آمن") == "احمد ابراهيم امن"


def test_normalize_arabic_strips_diacritics_and_tatweel():
    assert normalize_arabic("السَّلامُ عـليكم") == "السلام عليكم"


def test_split_sentences_arabic_question_mark():
    parts = split_sentences("ما عاصمة مصر؟ القاهرة هي العاصمة.")
    assert parts == ["ما عاصمة مصر؟", "القاهرة هي العاصمة."]


def test_chunk_text_respects_size():
    text = " ".join(f"جملة رقم {i} للاختبار." for i in range(40))
    chunks = chunk_text(text, size=100, overlap=20)
    assert len(chunks) > 3
    assert all(len(c) <= 100 for c in chunks)


def test_chunk_text_rejects_bad_overlap():
    try:
        chunk_text("نص", size=10, overlap=10)
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_unbroken_long_token_and_negative_overlap():
    import pytest
    assert all(len(x)<=10 for x in chunk_text('x'*101,size=10,overlap=3))
    with pytest.raises(ValueError):chunk_text('text',size=10,overlap=-1)


def test_chunking_empty_and_maximum_overlap_terminates():
    assert chunk_text('   ',size=10,overlap=9)==[]
    chunks=chunk_text('ا'*40,size=10,overlap=9)
    assert chunks and len(chunks)<=40 and all(len(c)<=10 for c in chunks)
