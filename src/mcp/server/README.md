# PubMed MCP Server

Exposes `search_pubmed` and `get_abstract` from `src/agents/tools.py` as an MCP server. Runs locally over stdio.

## Run

From the repo root:

```bash
pip install -r src/mcp/server/requirements.txt
python src/mcp/server/server.py
```

You don't usually run the server yourself, because your MCP client starts it.

## Test

```bash
python src/mcp/server/test_client.py
```

## Connect to Claude Code

```bash
claude mcp add pubmed -- "$(which python)" "$(pwd)/src/mcp/server/server.py"
```

## Inputs and outputs

| Tool | Takes | Returns |
|---|---|---|
| `search_pubmed` | `query` | Up to 5 PMIDs |
| `get_abstract` | `pmid` | `pmid`, `found`, `title`, `abstract`, `year`, `journal`, `authors` |

See [TOOL-CONTRACT.md](TOOL-CONTRACT.md) for field types.
