"""Agent 1: Searcher.

Claude (Haiku) plans up to MAX_SEARCHES PubMed queries.
Python runs them, then fetches abstracts for the top PMIDs of every query.
A failed PubMed request is skipped; the run stops only if all of them fail.
"""

import time
from itertools import zip_longest

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from agents.config import (
    MAX_ABSTRACTS,
    MAX_SEARCHES,
    REQUEST_DELAY,
    SEARCHER_MODEL,
    call_tool,
)
from agents.state import PipelineState
from agents.tools import get_abstract, search_pubmed

SYSTEM_PROMPT = f"""You plan PubMed searches for a biomedical research question.

Return between 1 and {MAX_SEARCHES} short PubMed queries that together cover the question.

Rules:
1. Use specific medical terms (conditions, interventions, outcomes, populations).
2. Make each query different: vary the wording or focus on a different population or outcome.
3. Keep queries short (3 to 8 words). No quotes, no filters, no explanations.
"""


class SearchPlan(BaseModel):
    queries: list[str] = Field(description="PubMed search queries")


llm = ChatAnthropic(model=SEARCHER_MODEL, max_tokens=512)
planner = llm.with_structured_output(SearchPlan)


def plan_queries(question: str) -> list[str]:
    """Ask Claude for queries; fall back to the raw question if it returns nothing."""
    plan = planner.invoke(
        [SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=question)]
    )
    queries = []
    if plan is not None:
        queries = [q.strip() for q in plan.queries if q and q.strip()]
    return (queries or [question])[:MAX_SEARCHES]


def merge_results(search_log: list[dict]) -> list[str]:
    """Take PMIDs from each search in turn, so every query gets a share of MAX_ABSTRACTS."""
    pmids: list[str] = []
    for same_rank in zip_longest(*(search["pmids"] for search in search_log)):
        for pmid in same_rank:
            if pmid and pmid not in pmids:
                pmids.append(pmid)
    return pmids


def searcher_node(state: PipelineState) -> dict:
    question = state["question"]
    queries = plan_queries(question)
    notes = list(state.get("notes", []))

    search_log = []
    failed_searches = 0
    for query in queries:
        try:
            found = call_tool(search_pubmed, query=query)
        except Exception as error:
            found = []
            failed_searches += 1
            notes.append(f"searcher: search failed for '{query}': {error}")
        time.sleep(REQUEST_DELAY)
        search_log.append({"query": query, "pmids": [str(p) for p in (found or [])]})

    # An outage must not be reported to the user as "no evidence"
    if failed_searches == len(queries):
        raise RuntimeError("Every PubMed search failed. Check the connection and try again.")

    # Fetch abstracts; keep only records that really have abstract text
    pmids = merge_results(search_log)
    selected = pmids[:MAX_ABSTRACTS]
    abstracts: dict = {}
    failed_fetches = 0
    for pmid in selected:
        try:
            record = call_tool(get_abstract, pmid=pmid)
        except Exception as error:
            record = None
            failed_fetches += 1
            notes.append(f"searcher: could not fetch PMID {pmid}: {error}")
        time.sleep(REQUEST_DELAY)
        if record and record.get("found") and record.get("abstract"):
            abstracts[pmid] = record

    if selected and failed_fetches == len(selected):
        raise RuntimeError("Every PubMed abstract request failed. Check the connection and try again.")

    notes.append(
        f"searcher: {len(queries)} queries, {len(pmids)} PMIDs, "
        f"{len(abstracts)} abstracts with text"
    )
    return {
        "queries": queries,
        "search_log": search_log,
        "abstracts": abstracts,
        "notes": notes,
    }
