# 04. Citation Check

The check is in `src/agents/citations.py`.

## How it works
1. A regular expression finds PMIDs written after `PMID` or `PMIDs`.
2. The code collects the PMIDs whose abstract text came back from a tool call.
3. A set difference finds cited PMIDs that are not in that collection.

```text
cited      = {"111", "999"}
retrieved  = {"111", "222"}
missing    = cited - retrieved = {"999"}  -> check fails
```

## Result
```python
{"passed": True, "cited": ["..."], "not_retrieved": []}
```
It fails if no recognized citation exists, or if a cited PMID's abstract was never retrieved. A PMID that only appeared in search results does not count.

## What it does NOT verify
**A pass does not mean the summary is accurate.** The check does not:
- Compare claims or numbers with the abstract
- Find uncited claims, if the summary has at least one citation
- Catch citations written in other formats
- Judge study quality or relevance

Check important claims against the original articles.

## Follow-up questions
The chatbot keeps earlier tool messages in its history, so a follow-up can cite an abstract retrieved earlier in the same chat.
