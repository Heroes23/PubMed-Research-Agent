"""Agent 1: Searcher.

Claude (Haiku) plans up to MAX_SEARCHES PubMed queries.
Python runs them, then fetches abstracts for the top PMIDs.
"""

import time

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
from tools import get_abstract, search_pubmed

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


def searcher_node(state: PipelineState) -> dict:
    question = state["question"]
    queries = plan_queries(question)

    # Run each search, collect unique PMIDs in order
    search_log = []
    pmids: list[str] = []
    for query in queries:
        found = call_tool(search_pubmed, query=query)
        time.sleep(REQUEST_DELAY)
        found = [str(p) for p in (found or [])]
        search_log.append({"query": query, "pmids": found})
        for pmid in found:
            if pmid not in pmids:
                pmids.append(pmid)

    # Fetch abstracts; keep only records that really have abstract text
    abstracts: dict = {}
    for pmid in pmids[:MAX_ABSTRACTS]:
        record = call_tool(get_abstract, pmid=pmid)
        time.sleep(REQUEST_DELAY)
        if record and record.get("found") and record.get("abstract"):
            abstracts[pmid] = record

    notes = list(state.get("notes", []))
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
