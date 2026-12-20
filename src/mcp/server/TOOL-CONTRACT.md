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
| `year` | integer or null | new |
| `journal` | string or null | new |
| `authors` | list of strings | new, e.g. `"Margolis KL"` |

`year`, `journal` and `authors` come from `src/agents/tools.py`, so both the agents and the MCP server get them.

When an article isn't found, `src/agents/tools.py` returns only `pmid` and `found`. The MCP server fills in the other fields with null or empty values, so its output always has the same shape.
