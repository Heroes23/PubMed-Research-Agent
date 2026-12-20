# 08. Troubleshooting Log

| Problem | Cause | Fix |
|---|---|---|
| `get_abstract` returned `"found": false` | The base URL already ended in `esearch.fcgi`, so the fetch URL had both endpoints | Keep a shared `BASE_URL` and add each endpoint in its tool |
| `ImportError` mentioning a circular import | Agent code was pasted into `tools.py`, so it imported itself | Put agent code in `agent.py` and tool code in `tools.py` |
| Repeated `missing ScriptRunContext` warnings | A Streamlit file was run with `python` | Use `streamlit run` or `python -m streamlit run` |
| Cloud `ModuleNotFoundError` for LangChain | `requirements.txt` was not on GitHub | Commit and push it |
| No access code screen on the live app | The code for it was commented out | Uncomment it and push |
| `AnthropicConnectionError` with `LocalProtocolError` | See below | See below |
| `ImportError` at an `agents.*` import in `api.py` right after a merge (for example `cannot import name 'rag_caption'`) | Streamlit Cloud updated the files but kept the old modules in memory. This happened after PR #5, before `api.py` reloaded stale modules itself | Fixed in `api.py`: it reloads `src/agents/` and `src/rag/` when their files change. If it happens again, check the app log, then **Reboot app** (needs admin access) |
| Chat says "The evidence database is unavailable right now" | RAG is required by default, and `RAG_DATABASE_URL` is missing, the database is unreachable, a query timed out (15 s statement or 5 s lock timeout), or the embedding model failed to load | Read the `RagUnavailableError` traceback in the app logs; its cause names the real error. Check the secret, the database's network access and the `vector` extension. For local work without a database, set `RAG_REQUIRED=false` |

## Local `ModuleNotFoundError: langchain_core`
The likely cause was running a Python environment that did not have the packages. A later terminal prompt showed `(base)` instead of the project environment. A local fix was not confirmed.

```bash
conda activate zaed_sessions_11
python -m pip install -r src/agents/requirements.txt
python -m streamlit run src/agents/api.py
```

## Debugging the connection error
1. The page showed only "Something went wrong", so temporary debug output was added.
2. It showed `AnthropicConnectionError` caused by `LocalProtocolError`.
3. A key check that never printed the key first showed that **no API key was loaded**.
4. After the secrets were fixed, the key loaded, but one more check still showed the error.
5. The app then started working. The debug code was removed.

**The exact final cause was not confirmed.** One likely explanation is that the running app still held an old key until it was restarted, because the Claude client is created when `agent.py` is first imported.

A separate local test with a fake key showed that a trailing space or line break in a key can also cause a connection error.

## Debugging lessons
- Read the real error before changing code.
- Check settings with true/false tests, without printing secret values.
- Remove debug output from a shared app once the problem is solved.
- Reboot the app if new secrets do not take effect.
