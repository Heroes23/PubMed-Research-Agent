"""Optional RAG retrieval node for the agent LangGraph pipeline."""

import os
from pathlib import Path

from dotenv import load_dotenv

from agents.state import PipelineState


AGENT_DIR = Path(__file__).resolve().parent
ROOT = AGENT_DIR.parents[1]
load_dotenv(ROOT / ".env")
load_dotenv(AGENT_DIR / ".env")
RAG_TOP_K = int(os.getenv("RAG_TOP_K", "20"))


def rag_node(state: PipelineState) -> dict:
    """Index retrieved abstracts and return exact sentence candidates.

    RAG is optional so the production Streamlit app remains usable without a
    pgvector database. When RAG_DATABASE_URL is not configured or retrieval
    fails, the pipeline continues with full abstracts and records that fallback.
    """
    abstracts = state.get("abstracts", {})
    if not abstracts:
        return {
            "rag_candidates": [],
            "rag_abstracts": {},
            "notes": list(state.get("notes", [])) + ["rag: skipped because no abstracts were retrieved"],
        }

    database_url = os.getenv("RAG_DATABASE_URL")
    if not database_url:
        return {
            "rag_candidates": [],
            "rag_abstracts": {},
            "notes": list(state.get("notes", [])) + [
                "rag: unavailable because RAG_DATABASE_URL is not configured; using full abstracts"
            ],
        }

    try:
        import psycopg
        from rag import index_abstracts, retrieve_sentences

        with psycopg.connect(database_url) as connection:
            indexed = index_abstracts(abstracts, connection=connection)
            candidates = retrieve_sentences(
                state["question"],
                list(abstracts),
                top_k=RAG_TOP_K,
                connection=connection,
            )
    except Exception as error:
        return {
            "rag_candidates": [],
            "rag_abstracts": {},
            "notes": list(state.get("notes", [])) + [
                f"rag: unavailable ({type(error).__name__}); using full abstracts"
            ],
        }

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
    return {"rag_candidates": candidates, "rag_abstracts": rag_abstracts, "notes": notes}
