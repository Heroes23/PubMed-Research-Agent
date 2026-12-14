from rag import split_abstract_sentences
from rag import rag as rag_module
from rag.metrics import (
    exact_text_rate,
    pmid_scope_rate,
    precision_at_k,
    recall_at_k,
    unique_pmid_count,
)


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


def test_precision_recall_and_pmid_metrics():
    relevant = {
        ("123", "A relevant sentence."),
        ("456", "Another relevant sentence."),
    }
    retrieved = [
        {"pmid": "123", "text": "A relevant sentence."},
        {"pmid": "789", "text": "An irrelevant sentence."},
    ]

    assert precision_at_k(retrieved, relevant, 2) == 0.5
    assert recall_at_k(retrieved, relevant, 2) == 0.5
    assert pmid_scope_rate(retrieved, {"123", "789"}) == 1.0
    assert pmid_scope_rate(retrieved, {"123"}) == 0.5
    assert unique_pmid_count(retrieved) == 2


def test_exact_text_rate_requires_exact_source_match():
    abstracts = {
        "123": {"abstract": "A relevant sentence. Another sentence follows."},
    }
    retrieved = [
        {"pmid": "123", "text": "A relevant sentence."},
        {"pmid": "123", "text": "A rewritten relevant finding."},
    ]

    assert exact_text_rate(retrieved, abstracts) == 0.5


def test_returned_pmids_must_be_in_allowed_set():
    allowed_pmids = {"123", "456"}
    retrieved = [
        {"pmid": "123", "text": "A sentence from an allowed PMID."},
        {"pmid": "999", "text": "A sentence outside the allowed set."},
    ]

    assert pmid_scope_rate(retrieved, allowed_pmids) == 0.5
