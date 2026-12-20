# 05. Streamlit Chatbot

The live chatbot is `src/agents/api.py`. It imports the LangGraph agent directly, so no separate API server is needed.

## Features
| Feature | How it works |
|---|---|
| Example questions | Buttons shown on an empty chat |
| Chat input | `st.chat_input`, up to 500 characters |
| Chat display | `st.session_state.chat` |
| Agent memory | `st.session_state.history`, including tool results |
| New chat | Sidebar button that clears both |
| Access code | Compared with `APP_ACCESS_CODE` using `secrets.compare_digest` |
| Chat limit | 5 questions per chat (`MAX_TURNS`) |
| Daily limit | `DAILY_LIMIT`, default 20, shared by all visitors |
| One run at a time | A shared lock; other users see a "busy" message |
| Citation note | Added under each answer |
| Evidence caption | Grey line under each answer, e.g. "Evidence retrieval: 20 sentences from 7 of 8 abstracts · Answered in 54 s". It shows what the Extractor read and how long the answer took. It does not name RAG |
| Use RAG (dev) toggle | **Developer setting.** See below |
| Notices | Not medical advice, no patient information, not affiliated, NCBI disclaimer link |

Each question, including a follow-up, can use up to 3 new searches.

## Developer setting: "Use RAG (dev)" toggle
**For development and testing only, not a user feature.** It is in the sidebar so the team can compare answers with and without RAG on the live app, without changing Streamlit secrets or redeploying.

- **On (default):** normal behaviour. RAG picks the most relevant sentences, and the caption reads "Evidence retrieval: 20 sentences from 7 of 8 abstracts".
- **Off:** RAG is skipped and the Extractor reads the full abstracts. The caption reads "Evidence retrieval: full text of 8 abstracts".
- **Scope:** the setting applies to one browser session only. Other visitors keep RAG on, and a page reload turns it back on.
- **No database needed when off.** Turning it off bypasses `RAG_REQUIRED`, so it never shows the "evidence database is unavailable" error, and it is not reported as a failure.
- **Limits still apply.** Each question still counts toward `DAILY_LIMIT`, so a with/without comparison uses two questions per test question.
- **Where it lives in the code.** Each spot is marked `DEV ONLY` (or "DEV toggle") with an inline comment:
  - `src/agents/api.py`: the `st.toggle(..., key="use_rag")` in the sidebar, the `use_rag` parameter of `run_agent`, and the `use_rag=st.session_state.get("use_rag", True)` argument where it is called
  - `src/agents/graph.py`: the `use_rag` argument of `run_question`, which also guards `check_rag_configured()`
  - `src/agents/state.py`: the `use_rag` key in `PipelineState`
  - `src/agents/retrieval.py`: the early return in `rag_node`, and the `use_rag is False` check in `rag_caption`
- **Remove it once the RAG comparison is finished.** Delete every spot listed above, plus the toggle tests in `src/rag/indicator/test_indicator.py` (`test_dev_toggle_skips_rag_without_database_or_error`, `test_use_rag_is_declared_in_pipeline_state`, `test_run_question_with_toggle_off_skips_the_required_rag_check`, and the `use_rag` caption assertion).

## Limits of these protections
- The daily count is stored in memory, so it **resets when the app restarts**. It is not a firm spending cap.
- The code does not limit wrong access code attempts. Use a long, hard to guess code.
- Chats are not saved by the app.
- Every question uses the app owner's Anthropic API credits.

## UI ideas (not in the current code)
- Shorter header, with extra detail in the sidebar
- Clickable PMID links
- A color theme in `.streamlit/config.toml`
- Progress messages showing searches and abstracts read
