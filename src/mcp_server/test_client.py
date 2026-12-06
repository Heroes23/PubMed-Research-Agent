# Tests the MCP server: starts it, calls both tools, checks the fields
# Run: python3 src/mcp_server/test_client.py

import asyncio
import sys
from pathlib import Path

from mcp import Client
from mcp.client.stdio import StdioServerParameters

SERVER = Path(__file__).resolve().parent / "server.py"


async def main():
    server = StdioServerParameters(command=sys.executable, args=[str(SERVER)])

    async with Client(server) as client:
        tools = [t.name for t in (await client.list_tools()).tools]
        print("Tools:", tools)

        result = await client.call_tool("search_pubmed", {"query": "telehealth hypertension management"})
        pmids = result.structured_content["result"]
        print("PMIDs:", pmids)
        assert pmids, "search returned no PMIDs"

        result = await client.call_tool("get_abstract", {"pmid": pmids[0]})
        article = result.structured_content
        print("Title:", article["title"])
        print("Year:", article["year"], "| Journal:", article["journal"], "| Authors:", len(article["authors"]))

        for field in ["pmid", "found", "title", "abstract", "year", "journal", "authors"]:
            assert field in article, f"missing field: {field}"
        assert article["found"] is True

        result = await client.call_tool("get_abstract", {"pmid": "99999999"})
        assert result.structured_content["found"] is False, "fake PMID should not be found"

    print("All checks passed.")


asyncio.run(main())
