# MCP server for the PubMed tools in src/tools.py
# Run: python3 src/mcp_server/server.py

import json
import sys
import threading
import time
from pathlib import Path
from typing import TypedDict
from urllib.parse import urlencode
from urllib.request import urlopen

from mcp.server import MCPServer

# Let us import tools.py from src/ so we reuse it instead of copying it
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import BASE_URL, get_abstract as tools_get_abstract, search_pubmed as tools_search_pubmed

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


# What get_abstract returns. The first four fields come from tools.py and must not change.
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

    # Get year, journal and authors from esummary (tools.py doesn't return them)
    wait_for_ncbi()
    params = {"db": "pubmed", "id": pmid, "retmode": "json"}
    with urlopen(f"{BASE_URL}/esummary.fcgi?{urlencode(params)}", timeout=30) as response:
        summary = json.load(response)["result"][pmid]

    year = summary.get("pubdate", "")[:4]
    article["year"] = int(year) if year.isdigit() else None
    article["journal"] = summary.get("fulljournalname") or None
    article["authors"] = [a["name"] for a in summary.get("authors", [])]
    return article


if __name__ == "__main__":
    mcp.run()
