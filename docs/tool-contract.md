# Tool Contract

Don't rename or remove `pmid`, `found`, `title` or `abstract`. New fields are fine.

## search_pubmed

- **Input:** `query` (string)
- **Output:** a list of up to 5 PMIDs (strings)

## get_abstract

- **Input:** `pmid` (string)
- **Output:**

| Field | Type | Notes |
|---|---|---|
| `pmid` | string | |
| `found` | boolean | false if the article doesn't exist |
| `title` | string or null | |
| `abstract` | string or null | |
| `year` | integer or null | new, MCP server only |
| `journal` | string or null | new, MCP server only |
| `authors` | list of strings | new, MCP server only |

The agents call `src/tools.py` directly, so they don't get the new fields yet.
