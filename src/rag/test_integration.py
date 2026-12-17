"""Integration contract tests for RAG and the agent pipeline."""

from pathlib import Path

import pytest

from agents.conversation import question_with_history, retrieval_question
from agents import retrieval as agent_retrieval
from agents.retrieval import abstracts_for_extraction, rag_node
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
    monkeypatch.setattr(agent_retrieval, "RAG_REQUIRED", False)  # explicit opt-out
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


def test_successful_empty_rag_does_not_restore_full_abstracts():
    full_abstracts = {
        "123": {"pmid": "123", "title": "Test", "abstract": "Full text."}
    }

    selected = abstracts_for_extraction({
        "abstracts": full_abstracts,
        "rag_abstracts": {},
        "rag_succeeded": True,
    })

    assert selected == {}


def test_unavailable_rag_uses_full_abstracts():
    full_abstracts = {"123": {"pmid": "123", "abstract": "Full text."}}

    assert abstracts_for_extraction({"abstracts": full_abstracts}) == full_abstracts


def test_required_rag_fails_when_database_url_is_missing(monkeypatch):
    monkeypatch.delenv("RAG_DATABASE_URL", raising=False)
    monkeypatch.setattr(agent_retrieval, "RAG_REQUIRED", True)
    state = {
        "question": "Does telehealth help hypertension?",
        "abstracts": {"123": {"pmid": "123", "abstract": "A finding."}},
        "notes": [],
    }

    with pytest.raises(agent_retrieval.RagUnavailableError, match="RAG_DATABASE_URL"):
        rag_node(state)


def test_agent_package_does_not_shadow_rag_package():
    # Streamlit puts src/agents/ first on sys.path, so an agents/rag.py would
    # be imported instead of the src/rag/ package.
    assert not (Path(agent_retrieval.__file__).parent / "rag.py").exists()
    assert agent_retrieval.retrieve_sentences.__module__ == "rag.rag"


def test_retrieval_question_puts_current_question_first_without_answers():
    history = [
        HumanMessage(content="Does telehealth help hypertension?"),
        ToolMessage(content="retrieved abstract payload", tool_call_id="rag-123"),
        AIMessage(content="A long assistant answer that should not be embedded."),
    ]

    text = retrieval_question("What about pregnancy?", history)

    assert text == "What about pregnancy?\nDoes telehealth help hypertension?"
    assert retrieval_question("First question?", []) == "First question?"


def test_rag_node_embeds_rag_question_not_chat_history(monkeypatch):
    seen = {}

    class FakeCursor:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def execute(self, sql):
            seen.setdefault("sql", []).append(sql)

    class FakeConnection:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def cursor(self):
            return FakeCursor()

    def fake_connect(url, **kwargs):
        seen["connect_timeout"] = kwargs.get("connect_timeout")
        return FakeConnection()

    def fake_retrieve(question, pmids, top_k, connection):
        seen["question"] = question
        return [{"pmid": "123", "text": "Blood pressure improved."}]

    monkeypatch.setenv("RAG_DATABASE_URL", "postgresql://example")
    monkeypatch.setattr(agent_retrieval.psycopg, "connect", fake_connect)
    monkeypatch.setattr(agent_retrieval, "index_abstracts", lambda abstracts, connection: 1)
    monkeypatch.setattr(agent_retrieval, "retrieve_sentences", fake_retrieve)

    result = rag_node({
        "question": "Previous conversation: ...\n\nCurrent question:\nWhat about pregnancy?",
        "rag_question": "What about pregnancy?\nDoes telehealth help hypertension?",
        "abstracts": {"123": {"pmid": "123", "title": "T", "abstract": "Blood pressure improved."}},
        "notes": [],
    })

    assert seen["question"] == "What about pregnancy?\nDoes telehealth help hypertension?"
    assert seen["connect_timeout"] == agent_retrieval.RAG_CONNECT_TIMEOUT
    # Query and lock timeouts are set for both the indexing and the retrieval transaction
    assert sum("SET LOCAL statement_timeout" in sql for sql in seen["sql"]) == 2
    assert sum("SET LOCAL lock_timeout" in sql for sql in seen["sql"]) == 2
    assert result["rag_succeeded"] is True
    assert result["rag_abstracts"]["123"]["abstract"] == "Blood pressure improved."


def test_rag_question_is_declared_in_pipeline_state():
    # LangGraph silently drops input keys that the state schema does not declare,
    # so without this field rag_node would fall back to the history-prefixed question.
    from agents.state import PipelineState

    assert "rag_question" in PipelineState.__annotations__


def _state_with_abstract():
    return {
        "question": "Does telehealth help hypertension?",
        "abstracts": {"123": {"pmid": "123", "abstract": "Blood pressure improved."}},
        "notes": [],
    }


def test_rag_is_required_unless_explicitly_disabled():
    assert agent_retrieval.parse_rag_required(None) is True
    assert agent_retrieval.parse_rag_required("") is True
    assert agent_retrieval.parse_rag_required("true") is True
    assert agent_retrieval.parse_rag_required("ture") is True  # typo must not disable RAG
    for off in ("false", "False", "0", "no", "off"):
        assert agent_retrieval.parse_rag_required(off) is False


def test_required_rag_fails_when_database_is_unreachable(monkeypatch):
    def broken_connect(url, **kwargs):
        raise OSError("connection refused")

    monkeypatch.setenv("RAG_DATABASE_URL", "postgresql://example")
    monkeypatch.setattr(agent_retrieval, "RAG_REQUIRED", True)
    monkeypatch.setattr(agent_retrieval.psycopg, "connect", broken_connect)

    with pytest.raises(agent_retrieval.RagUnavailableError) as raised:
        rag_node(_state_with_abstract())

    # The original error is chained, so the app log shows the real cause
    assert isinstance(raised.value.__cause__, OSError)


def test_optional_rag_failure_is_logged_and_noticed(monkeypatch, caplog):
    def broken_connect(url, **kwargs):
        raise OSError("connection refused by secret-host.example")

    monkeypatch.setenv("RAG_DATABASE_URL", "postgresql://example")
    monkeypatch.setattr(agent_retrieval, "RAG_REQUIRED", False)
    monkeypatch.setattr(agent_retrieval.psycopg, "connect", broken_connect)

    with caplog.at_level("ERROR", logger="agents.retrieval"):
        result = rag_node(_state_with_abstract())

    assert caplog.records[-1].exc_info is not None
    assert result["rag_error"] == "OSError"
    notice = agent_retrieval.rag_notice(result)
    assert notice and "secret-host" not in notice
    assert agent_retrieval.rag_notice({"rag_succeeded": True}) == ""


def test_rag_is_required_when_env_var_is_unset():
    # Import the real module in a clean process (no RAG env vars, .env files ignored),
    # so this fails if the module-level default ever goes back to optional.
    import os
    import subprocess
    import sys

    src = str(Path(agent_retrieval.__file__).resolve().parents[1])
    env = {k: v for k, v in os.environ.items() if not k.startswith("RAG_")}
    env["PYTHONPATH"] = src
    code = (
        "import dotenv; dotenv.load_dotenv = lambda *a, **k: False\n"
        "import agents.retrieval as r\n"
        "assert r.RAG_REQUIRED is True, r.RAG_REQUIRED\n"
        "try:\n"
        "    r.check_rag_configured()\n"
        "except r.RagUnavailableError:\n"
        "    print('ok')\n"
    )
    result = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True)
    assert result.stdout.strip() == "ok", result.stderr


def test_check_rag_configured_allows_opt_out_and_configured_url(monkeypatch):
    monkeypatch.delenv("RAG_DATABASE_URL", raising=False)
    monkeypatch.setattr(agent_retrieval, "RAG_REQUIRED", False)
    agent_retrieval.check_rag_configured()  # opt-out: no error

    monkeypatch.setattr(agent_retrieval, "RAG_REQUIRED", True)
    monkeypatch.setenv("RAG_DATABASE_URL", "postgresql://example")
    agent_retrieval.check_rag_configured()  # configured: no error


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
