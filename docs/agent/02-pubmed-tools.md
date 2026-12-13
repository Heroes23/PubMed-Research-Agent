# 02. PubMed Tools

Both tools are in `src/agents/tools.py`. They call the PubMed E-utilities API and use LangChain's `@tool` decorator.

| Tool | Input | Output | Endpoint | Response format |
|---|---|---|---|---|
| `search_pubmed` | `query: str` | Up to 5 PMIDs | `esearch.fcgi` | JSON |
| `get_abstract` | `pmid: str` | Title and abstract | `efetch.fcgi` | XML |

## Key ideas
- **PMID:** PubMed's unique ID for an article record. The code treats it as a string.
- **`@tool`:** the function name, docstring and type hints describe the tool to the model.
- **`.invoke()`:** how to call a LangChain tool from Python.
- **XML parsing:** `xml.etree.ElementTree`, part of the standard library. Labeled sections such as Methods and Results are joined.

## Example
Run from the `src` folder:
```python
from agents.tools import get_abstract, search_pubmed

pmids = search_pubmed.invoke({"query": "telehealth hypertension management"})
print(pmids)
print(get_abstract.invoke({"pmid": pmids[0]}))
```

## Test it
From the repo root:
```bash
python src/agents/tools.py
```
During the build, the search returned five PMIDs. For the first one (`36357066`, "Telehealth and Hypertension Management."), `get_abstract` returned the title and abstract. Search results can change over time.

## Missing data
| Result | Meaning |
|---|---|
| `"found": false` | No standard journal article record was found in the response |
| `"abstract": null` | A record was found, but no abstract text was extracted |

## Current limits
- `get_abstract` does not return the publication year, authors or journal.
- No `tool` or `email` parameters are sent to NCBI. NCBI encourages them.
- NCBI asks for no more than 3 requests per second without an API key.
