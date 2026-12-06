# MCP Server

## What I did

- Built a local MCP server in `src/mcp_server/server.py` that exposes `search_pubmed` and `get_abstract`.
- It reuses the functions in `src/tools.py` and doesn't change them.
- Added `year`, `journal` and `authors` to `get_abstract`. They come from a second PubMed request (esummary).
- Added a 0.4 second wait between PubMed requests for NCBI's rate limit.
- Wrote a test script, `src/mcp_server/test_client.py`.
- Added `mcp` to `requirements.txt`.

## Testing

See [test-results.md](test-results.md) for the Claude Code tests, with every citation checked against PubMed.

## Next

- Switch the agents over to the MCP server once the agent work is done.
- Hosting.
- Compare answers on the question set with and without MCP.
