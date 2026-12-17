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
| Notices | Not medical advice, no patient information, not affiliated, NCBI disclaimer link |

Each question, including a follow-up, can use up to 3 new searches.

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
