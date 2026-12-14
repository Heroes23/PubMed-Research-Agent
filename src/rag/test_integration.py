"""Integration contract tests for RAG and the agent pipeline."""

import os

from agents.rag import rag_node


def test_rag_node_falls_back_when_database_is_not_configured(monkeypatch):
    monkeypatch.delenv("RAG_DATABASE_URL", raising=False)
    state = {
        "question": "Does telehealth help manage hypertension?",
        "abstracts": {
            "123": {"pmid": "123", "title": "Test", "abstract": "Blood pressure improved."}
        },
        "notes": ["searcher: 1 abstract"],
    }

    result = rag_node(state)

    assert result["rag_candidates"] == []
    assert result["rag_abstracts"] == {}
    assert "using full abstracts" in result["notes"][-1]


def test_rag_node_skips_when_no_abstracts_are_available():
    result = rag_node({"question": "A weak question", "abstracts": {}, "notes": []})

    assert result["rag_candidates"] == []
    assert result["rag_abstracts"] == {}
    assert "no abstracts" in result["notes"][-1]
