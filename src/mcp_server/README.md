# PubMed MCP Server

Exposes `search_pubmed` and `get_abstract` from `src/tools.py` as an MCP server, so MCP clients like Claude Desktop or Claude Code can use them. Runs locally over stdio.

## Run

```bash
pip install -r requirements.txt
python3 src/mcp_server/server.py
```

You don't usually run the server yourself, because your MCP client starts it.

## Test

```bash
python3 src/mcp_server/test_client.py
```

## Connect to Claude Code

```bash
claude mcp add pubmed -- python3 "$(pwd)/src/mcp_server/server.py"
```

## Inputs and outputs

| Tool | Takes | Returns |
|---|---|---|
| `search_pubmed` | `query` | Up to 5 PMIDs |
| `get_abstract` | `pmid` | `pmid`, `found`, `title`, `abstract`, `year`, `journal`, `authors` |

`year`, `journal` and `authors` are new. They come from a second PubMed request, so `tools.py` didn't have to change. See [docs/tool-contract.md](../../docs/tool-contract.md).
