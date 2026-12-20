# MCP server for the PubMed tools in src/agents/tools.py
# Run: python src/mcp/server/server.py

import sys
import threading
import time
from pathlib import Path
from typing import TypedDict

# Import the mcp package before adding src/ to the path, so src/mcp/ can never shadow it
from mcp.server import MCPServer

# Let us import the agents' tools from src/ so we reuse them instead of copying them
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from agents.tools import get_abstract as tools_get_abstract, search_pubmed as tools_search_pubmed

# NCBI allows about 3 requests per second, so wait 0.4s between requests.
# Tool calls can run at the same time, so a lock makes them take turns.
REQUEST_DELAY = 0.4
lock = threading.Lock()
last_request = 0.0


def wait_for_ncbi():
    global last_request
    with lock:
        wait = REQUEST_DELAY - (time.monotonic() - last_request)
        if wait > 0:
            time.sleep(wait)
        last_request = time.monotonic()


# What get_abstract returns. The first four fields must not change.
class Abstract(TypedDict):
    pmid: str
    found: bool
    title: str | None
    abstract: str | None
    year: int | None
    journal: str | None
    authors: list[str]


mcp = MCPServer(
    name="pubmed",
    instructions="Search PubMed and read abstracts. Research information only, not medical advice. "
                 "Abstracts only. Do not send patient information.",
)


@mcp.tool()
def search_pubmed(query: str) -> list[str]:
    """Search PubMed and return up to five matching article IDs (PMIDs)."""
    wait_for_ncbi()
    return tools_search_pubmed.invoke({"query": query})


@mcp.tool()
def get_abstract(pmid: str) -> Abstract:
    """Get the title, abstract, year, journal and authors of one PubMed article by its PMID."""
    wait_for_ncbi()
    article = tools_get_abstract.invoke({"pmid": pmid})

    if not article["found"]:
        return {"pmid": pmid, "found": False, "title": None, "abstract": None,
                "year": None, "journal": None, "authors": []}
    return article


if __name__ == "__main__":
    mcp.run()
