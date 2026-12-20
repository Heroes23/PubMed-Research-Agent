"""Unit tests for exact sentence splitting and the embedder cache."""

from rag import split_abstract_sentences
from rag.retrieval import rag as rag_module



def test_sentences_preserve_exact_original_text():
    abstract = (
        "Background: Monitoring improved blood pressure.  "
        "Results: Control was better at 12 months (P = .001). "
        "No benefit was found in pregnancy."
    )

    sentences = split_abstract_sentences(abstract)

    assert len(sentences) == 3
    for sentence in sentences:
        assert abstract[sentence.start:sentence.end] == sentence.text


def test_sentence_offsets_handle_newlines():
    abstract = "Methods: Adults were monitored.\nResults: Control improved."

    sentences = split_abstract_sentences(abstract)

    assert len(sentences) == 2
    assert sentences[0].text == "Methods: Adults were monitored."
    assert sentences[1].text == "Results: Control improved."


def test_empty_abstract_has_no_sentences():
    assert split_abstract_sentences("") == []


def test_default_embedder_is_cached_per_process(monkeypatch):
    calls = []

    class StubEmbedder:
        pass

    def create_embedder():
        calls.append(True)
        return StubEmbedder()

    monkeypatch.setattr(rag_module, "SentenceTransformerEmbedder", create_embedder)
    rag_module._default_embedder.cache_clear()
    try:
        first = rag_module.get_embedder()
        second = rag_module.get_embedder()
    finally:
        rag_module._default_embedder.cache_clear()

    assert first is second
    assert len(calls) == 1
