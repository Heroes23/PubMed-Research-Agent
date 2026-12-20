"""RAG retrieval node (required by default) for the agent LangGraph pipeline.

This module is deliberately not named rag.py: Streamlit puts src/agents/ first
on sys.path, so an agents/rag.py would shadow the src/rag/ package.
"""

import logging
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from agents.state import PipelineState
from rag import index_abstracts, retrieve_sentences


AGENT_DIR = Path(__file__).resolve().parent
ROOT = AGENT_DIR.parents[1]
load_dotenv(ROOT / ".env")
load_dotenv(AGENT_DIR / ".env")
RAG_TOP_K = int(os.getenv("RAG_TOP_K", "20"))


def parse_rag_required(value: str | None) -> bool:
    """Required unless explicitly turned off, so a typo cannot silently disable RAG."""
    return (value or "true").strip().lower() not in {"0", "false", "no", "off"}


# Required by default: if the database or embedding step fails, the question fails.
# Set RAG_REQUIRED=false only for local work without a database (falls back to full abstracts).
RAG_REQUIRED = parse_rag_required(os.getenv("RAG_REQUIRED"))
# The app serves one question at a time under a global lock, so a slow, locked or
# unreachable database must fail fast instead of blocking every other visitor.
RAG_CONNECT_TIMEOUT = 10  # seconds to establish the connection
RAG_STATEMENT_TIMEOUT = "15s"  # longest any single query may run
RAG_LOCK_TIMEOUT = "5s"  # longest any query may wait for a table lock

logger = logging.getLogger(__name__)


class RagUnavailableError(RuntimeError):
    """RAG is required but could not run (missing URL, database or embedding failure)."""

RAG_FALLBACK_NOTICE = (
    "*Note: evidence retrieval was unavailable for this question, so the answer was "
    "written from the full abstracts instead of the most relevant sentences. "
    "The error has been logged.*"
)


def check_rag_configured() -> None:
    """Fail before any Claude or PubMed call when required RAG has no database URL."""
    if RAG_REQUIRED and not os.getenv("RAG_DATABASE_URL"):
        raise RagUnavailableError("RAG_DATABASE_URL is not configured (RAG is required)")


def _limit_transaction(connection) -> None:
    """Apply query and lock timeouts to the transaction that is starting.

    SET LOCAL (rather than a connection option) is scoped to one transaction, so
    it also works behind connection poolers such as PgBouncer, which can reject
    startup options or hand each transaction to a different server connection.
    """
    with connection.cursor() as cursor:
        cursor.execute(f"SET LOCAL statement_timeout = '{RAG_STATEMENT_TIMEOUT}'")
        cursor.execute(f"SET LOCAL lock_timeout = '{RAG_LOCK_TIMEOUT}'")


def abstracts_for_extraction(state: PipelineState) -> dict:
    """Use full abstracts only when retrieval did not complete successfully."""
    if state.get("rag_succeeded"):
        return state.get("rag_abstracts", {})
    return state.get("abstracts", {})


def rag_notice(state: PipelineState) -> str:
    """User-facing note when RAG_REQUIRED=false and full abstracts were used instead."""
    return RAG_FALLBACK_NOTICE if state.get("rag_error") else ""


def rag_caption(state: PipelineState) -> str:
    """User-facing line showing what evidence the Extractor read (RAG is not named)."""
    n_abstracts = len(state.get("abstracts") or {})
    if state.get("rag_succeeded"):
        n_sentences = len(state.get("rag_candidates") or [])
        n_used = len(state.get("rag_abstracts") or {})
        return (
            f"Evidence retrieval: {n_sentences} sentence{'s' if n_sentences != 1 else ''} "
            f"from {n_used} of {n_abstracts} abstract{'s' if n_abstracts != 1 else ''}"
        )
    if "abstracts" in state and not n_abstracts:
        return "Evidence retrieval: no abstracts found"
    # `use_rag is False` is the DEV ONLY sidebar toggle; remove that part with the toggle
    if state.get("rag_error") or state.get("use_rag") is False:
        return (
            f"Evidence retrieval: full text of {n_abstracts} "
            f"abstract{'s' if n_abstracts != 1 else ''}"
        )
    return ""


def _fallback(state: PipelineState, error: str) -> dict:
    """Continue with full abstracts, but record why so the app can surface it."""
    return {
        "rag_candidates": [],
        "rag_abstracts": {},
        "rag_succeeded": False,
        "rag_error": error,
        "notes": list(state.get("notes", [])) + [f"rag: unavailable ({error}); using full abstracts"],
    }


def rag_node(state: PipelineState) -> dict:
    """Index retrieved abstracts and return exact sentence candidates.

    RAG is required by default: when RAG_DATABASE_URL is not configured or
    retrieval fails, this raises RagUnavailableError and the question fails.
    With RAG_REQUIRED=false the pipeline instead continues with full abstracts,
    logs the failure, and sets rag_error so the chat can tell the user.
    """
    abstracts = state.get("abstracts", {})
    if not abstracts:
        return {
            "rag_candidates": [],
            "rag_abstracts": {},
            "rag_succeeded": False,
            "notes": list(state.get("notes", [])) + ["rag: skipped because no abstracts were retrieved"],
        }

    # DEV ONLY: the "Use RAG (dev)" sidebar toggle sets use_rag=False to compare answers with
    # and without RAG. This is a deliberate skip, not a failure, so it bypasses RAG_REQUIRED,
    # needs no database, and sets no rag_error; the Extractor reads the full abstracts.
    if state.get("use_rag") is False:
        return {
            "rag_candidates": [],
            "rag_abstracts": {},
            "rag_succeeded": False,
            "notes": list(state.get("notes", [])) + [
                "rag: turned off for this run by the developer toggle; using full abstracts"
            ],
        }

    database_url = os.getenv("RAG_DATABASE_URL")
    if not database_url:
        if RAG_REQUIRED:
            raise RagUnavailableError("RAG_DATABASE_URL is not configured (RAG is required)")
        logger.warning("RAG unavailable: RAG_DATABASE_URL is not configured; using full abstracts")
        return _fallback(state, "RAG_DATABASE_URL is not configured")

    try:
        with psycopg.connect(database_url, connect_timeout=RAG_CONNECT_TIMEOUT) as connection:
            _limit_transaction(connection)  # index_abstracts commits, ending this transaction
            indexed = index_abstracts(abstracts, connection=connection)
            _limit_transaction(connection)
            candidates = retrieve_sentences(
                # The full question can carry chat history, which would swamp the
                # embedding (the model truncates at 256 tokens), so use the short form
                state.get("rag_question") or state["question"],
                list(abstracts),
                top_k=RAG_TOP_K,
                connection=connection,
            )
    except Exception as error:
        if RAG_REQUIRED:
            raise RagUnavailableError(f"RAG retrieval failed ({type(error).__name__})") from error
        # Full traceback to the app logs; the message can name the host, so it is not shown to users
        logger.error("RAG retrieval failed; using full abstracts", exc_info=True)
        return _fallback(state, type(error).__name__)

    rag_abstracts = {}
    for candidate in candidates:
        pmid = str(candidate["pmid"])
        record = abstracts.get(pmid, {})
        existing = rag_abstracts.setdefault(
            pmid,
            {
                "pmid": pmid,
                "title": record.get("title", ""),
                "abstract": "",
            },
        )
        sentence = candidate["text"]
        if existing["abstract"]:
            existing["abstract"] += " " + sentence
        else:
            existing["abstract"] = sentence

    notes = list(state.get("notes", []))
    notes.append(
        f"rag: indexed {indexed} sentences, retrieved {len(candidates)} candidates"
    )
    return {
        "rag_candidates": candidates,
        "rag_abstracts": rag_abstracts,
        "rag_succeeded": True,
        "notes": notes,
    }
