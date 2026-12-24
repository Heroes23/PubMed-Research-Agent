# MCP

A local MCP server that lets MCP clients like Claude Code or Claude Desktop search PubMed and read abstracts. It exposes the Searcher's two tools, `search_pubmed` and `get_abstract`, by reusing `src/agents/tools.py`.

## Sections
Each folder has its own README.

| Folder | What it holds |
|---|---|
| [`server/`](server/README.md) | The server, its test script, requirements and the tool contract |
| [`testing/`](testing/README.md) | Results from testing the server in Claude Code, with every citation checked |

## What's done
- Local MCP server over stdio
- Reuses `src/agents/tools.py`, with no copied code
- `get_abstract` returns `year`, `journal` and `authors` (added in `src/agents/tools.py`, so the agents get them too)
- 0.4 second wait between PubMed requests for NCBI's rate limit
- Tested end to end in Claude Code on 3 questions; all 16 citations checked against PubMed

## Next
- Hosting
- Connect the agents to the server
- Compare answers on the question set with and without MCP

## Note
Don't add an `__init__.py` to `src/mcp/`. With one, this folder could shadow the `mcp` package the server depends on.
