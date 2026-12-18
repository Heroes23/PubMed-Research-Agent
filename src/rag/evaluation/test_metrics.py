"""Unit tests for the retrieval metrics used by evaluate.py."""

from rag.evaluation.metrics import (
    exact_text_rate,
    pmid_scope_rate,
    precision_at_k,
    recall_at_k,
    unique_pmid_count,
)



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
