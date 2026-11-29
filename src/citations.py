import json
import re

from langchain_core.messages import BaseMessage, ToolMessage

# Matches "PMID: 123", "PMID 123" and "PMIDs: 123, 456"
CITATION_PATTERN = re.compile(r"PMIDs?:?\s*(\d+(?:\s*[,;]\s*\d+)*)", re.IGNORECASE)


def cited_pmids(summary: str) -> set[str]:
    """Return every PMID cited in the summary."""
    return {
        pmid
        for group in CITATION_PATTERN.findall(summary)
        for pmid in re.findall(r"\d+", group)
    } 


def retrieved_pmids(messages: list[BaseMessage]) -> set[str]:
    """Return the PMIDs whose abstract text the agent actually received."""
    pmids = set()

    for message in messages:
        if not isinstance(message, ToolMessage) or message.status == "error":
            continue

        data = json.loads(message.content)

        # Search results are lists; abstract results are dictionaries
        if isinstance(data, dict) and data.get("abstract"):
            pmids.add(data["pmid"])

    return pmids


def check_citations(summary: str, messages: list[BaseMessage]) -> dict:
    """Compare cited PMIDs with retrieved abstracts."""
    cited = cited_pmids(summary)
    not_retrieved = cited - retrieved_pmids(messages)

    return {
        "passed": bool(cited) and not not_retrieved,
        "cited": sorted(cited),
        "not_retrieved": sorted(not_retrieved),
    }