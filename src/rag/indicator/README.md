# Indicator

The evidence caption under each answer and the dev-only "Use RAG (dev)" toggle (PR #5). The code is in `src/agents/` (`rag_caption` in `retrieval.py`, the toggle in `api.py`); `test_indicator.py` tests both.

| Case | Caption |
|---|---|
| RAG ran | "Evidence retrieval: 20 sentences from 7 of 8 abstracts" |
| RAG skipped | "Evidence retrieval: full text of 8 abstracts" |
| No search results | "Evidence retrieval: no abstracts found" |

The toggle turns RAG off for one browser session, for testing only. How it works and how to remove it: [`docs/agent/05-streamlit-chatbot.md`](../../../docs/agent/05-streamlit-chatbot.md).
