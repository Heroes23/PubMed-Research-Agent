"""Tests for the evidence caption under each answer and the DEV-only "Use RAG" toggle.

The code lives in src/agents/ (retrieval.py, graph.py, state.py, api.py); see README.md.
Delete the toggle tests here when the toggle is removed."""

import pytest

from agents import retrieval as agent_retrieval
from agents.retrieval import abstracts_for_extraction, rag_node



def _state_with_abstract():
    return {
        "question": "Does telehealth help hypertension?",
        "abstracts": {"123": {"pmid": "123", "abstract": "Blood pressure improved."}},
        "notes": [],
    }


def test_rag_caption_describes_what_the_extractor_received():
    abstracts = {str(i): {"pmid": str(i), "abstract": "x."} for i in range(8)}
    used = {str(i): {"pmid": str(i), "abstract": "x."} for i in range(7)}
    caption = agent_retrieval.rag_caption({
        "abstracts": abstracts,
        "rag_succeeded": True,
        "rag_candidates": [{"pmid": "1", "text": "x."}] * 20,
        "rag_abstracts": used,
    })
    assert caption == "Evidence retrieval: 20 sentences from 7 of 8 abstracts"

    fallback = agent_retrieval.rag_caption({"abstracts": abstracts, "rag_error": "OSError"})
    assert fallback == "Evidence retrieval: full text of 8 abstracts"
    one = agent_retrieval.rag_caption({"abstracts": {"1": {}}, "rag_error": "OSError"})
    assert one == "Evidence retrieval: full text of 1 abstract"

    assert agent_retrieval.rag_caption({"abstracts": {}}) == "Evidence retrieval: no abstracts found"
    # With the DEV toggle off, an empty search still says nothing was found
    assert agent_retrieval.rag_caption({"abstracts": {}, "use_rag": False}) == "Evidence retrieval: no abstracts found"
    # User-facing text never names RAG
    for state in ({"abstracts": {"1": {}}, "rag_succeeded": True}, {"abstracts": {"1": {}}, "rag_error": "x"}):
        assert "RAG" not in agent_retrieval.rag_caption(state)
    assert "RAG" not in agent_retrieval.RAG_FALLBACK_NOTICE
    assert agent_retrieval.rag_caption({}) == ""


def test_dev_toggle_skips_rag_without_database_or_error(monkeypatch):
    # The DEV-only "Use RAG" toggle must skip retrieval even when RAG is required
    # and no database is configured, and must not be reported as a failure.
    monkeypatch.delenv("RAG_DATABASE_URL", raising=False)
    monkeypatch.setattr(agent_retrieval, "RAG_REQUIRED", True)

    def no_db(*args, **kwargs):
        raise AssertionError("the toggle must not touch the database")

    monkeypatch.setattr(agent_retrieval.psycopg, "connect", no_db)
    state = {**_state_with_abstract(), "use_rag": False}

    result = rag_node(state)

    assert result["rag_succeeded"] is False
    assert "rag_error" not in result
    assert agent_retrieval.rag_notice(result) == ""
    assert abstracts_for_extraction({**state, **result}) == state["abstracts"]
    assert agent_retrieval.rag_caption({**state, **result}) == "Evidence retrieval: full text of 1 abstract"


def test_use_rag_is_declared_in_pipeline_state():
    # LangGraph drops undeclared input keys, which would silently ignore the toggle
    from agents.state import PipelineState

    assert "use_rag" in PipelineState.__annotations__


def test_run_question_with_toggle_off_skips_the_required_rag_check(monkeypatch):
    import agents.graph as graph_module

    monkeypatch.delenv("RAG_DATABASE_URL", raising=False)
    monkeypatch.setattr(agent_retrieval, "RAG_REQUIRED", True)
    seen = {}
    monkeypatch.setattr(graph_module.graph, "invoke", lambda state: seen.update(state) or state)

    graph_module.run_question("q", use_rag=False)  # must not raise RagUnavailableError
    assert seen["use_rag"] is False

    with pytest.raises(agent_retrieval.RagUnavailableError):
        graph_module.run_question("q")  # default stays required
