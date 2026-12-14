"""Integration contract tests for RAG and the agent pipeline."""

from agents.conversation import question_with_history
from agents.rag import rag_node
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage


def test_follow_up_question_includes_conversation_but_not_tool_payloads():
    history = [
        HumanMessage(content="Does telehealth help hypertension?"),
        ToolMessage(content="retrieved abstract payload", tool_call_id="rag-123"),
        AIMessage(content="It may help when paired with clinical support."),
    ]

    contextual_question = question_with_history("What about pregnancy?", history)

    assert "User: Does telehealth help hypertension?" in contextual_question
    assert "Assistant: It may help when paired with clinical support." in contextual_question
    assert "What about pregnancy?" in contextual_question
    assert "retrieved abstract payload" not in contextual_question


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
