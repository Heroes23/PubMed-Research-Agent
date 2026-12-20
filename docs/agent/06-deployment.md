# 06. Deployment

## Settings and secrets
| Name | Purpose |
|---|---|
| `ANTHROPIC_API_KEY` | Calls Claude |
| `APP_ACCESS_CODE` | Unlocks the chat |
| `DAILY_LIMIT` | Questions allowed per day |
| `RAG_DATABASE_URL` | PostgreSQL connection URL for the pgvector RAG index |
| `RAG_TOP_K` | Maximum retrieved evidence sentences per question (default `20`) |
| `RAG_REQUIRED` | Optional. Defaults to `true`: if RAG cannot run, the question fails. Set to `false` only for local work without a database |

**Never commit real values.** Locally they go in `src/agents/.env`, which `src/agents/.gitignore` excludes. That rule covers only `src/agents/`.

`.env` format:
```
ANTHROPIC_API_KEY=your-key
APP_ACCESS_CODE=your-access-code
DAILY_LIMIT=20
RAG_DATABASE_URL=postgresql://user:password@host:5432/database?sslmode=require
RAG_TOP_K=20
```

Streamlit Secrets format (TOML, with quotes):
```toml
ANTHROPIC_API_KEY = "your-key"
APP_ACCESS_CODE = "your-access-code"
DAILY_LIMIT = "20"
RAG_DATABASE_URL = "postgresql://user:password@host:5432/database?sslmode=require"
RAG_TOP_K = "20"
```

The RAG database is separate from Streamlit Community Cloud. Provision an externally reachable PostgreSQL database with the pgvector extension enabled, use a database role that can create and update `rag_sentences`, and require TLS for the connection. Put its connection URL in Streamlit Secrets; never commit the real URL. The app creates and updates the sentence table as questions are answered.

RAG is required by default. If `RAG_DATABASE_URL` is missing, the database cannot be reached, or the embedding step fails, the question fails: the chat shows "The evidence database is unavailable right now, so no answer was produced", and the full error, with its cause, goes to the app logs. The same happens if a database query runs longer than 15 seconds or waits more than 5 seconds for a lock, so a slow database cannot block the app (which answers one question at a time). No answer is written from the full abstracts instead.

To compare answers with and without RAG on the live app, use the **"Use RAG (dev)"** sidebar toggle. It is a developer-only setting that applies to one browser session; see `05-streamlit-chatbot.md`. No secrets change is needed.

To work locally without a database, set `RAG_REQUIRED=false` in `src/agents/.env`. The app then falls back to the full abstracts, logs the failure, and adds a note to the answer saying RAG was unavailable. Any value other than `false`, `0`, `no` or `off` keeps RAG required, so a typo cannot turn it off.

## Run locally
RAG is required, so start the local pgvector database first, or every question fails. From the repo root:
```bash
docker compose -f src/rag/retrieval/docker-compose.yml up -d
conda activate zaed_sessions_11
python -m pip install -r src/agents/requirements.txt
python -m streamlit run src/agents/api.py
```
In `src/agents/.env`, set `RAG_DATABASE_URL=postgresql://pubmed:pubmed@127.0.0.1:5433/pubmed_rag`. The `pgvector` host in `.env.example` works only inside Docker Compose. To run without a database, set `RAG_REQUIRED=false` instead.

## Streamlit Community Cloud
| Setting | Value |
|---|---|
| Repository | `Heroes23/PubMed-Research-Agent` |
| Branch | `main` |
| Main file | `src/agents/api.py` |
| URL | https://pubmedresearchagent01.streamlit.app/ |

- `src/agents/requirements.txt` must be on GitHub, so the packages get installed. Community Cloud looks in the main file's folder first.
- If the app was deployed with `src/api.py` as its main file, it has to be set up again with the new path. Copy the secrets first.
- Find secrets at share.streamlit.io: the menu next to the app, then Settings, then Secrets.
- Add `RAG_DATABASE_URL` to Secrets after provisioning the pgvector database. `RAG_TOP_K` is optional, and `RAG_REQUIRED` is not needed because RAG is required by default. Verify the database accepts connections from the app and that the `vector` extension is installed. If it does not, every question fails with the "evidence database is unavailable" message, and the cause appears in the app logs (the menu next to the app, then Manage app).
- After changing secrets, reboot the app if it still uses old values.

## Update the live app
```bash
git add <changed files>
git commit -m "Describe the change"
git push
```

Merging to `main` redeploys the app. Streamlit Cloud updates the files but keeps the running Python process, and that process still holds the modules it imported before the merge. `src/agents/api.py` handles this itself on the next page load. If any file under `src/agents/` or `src/rag/` changed since it was imported, the app drops those modules and imports them fresh. If an import still fails, it does the same and tries once more. The app log then shows "reloading src/agents and src/rag". No reboot is needed. If the app still fails after a merge, someone with admin access can use Manage app, then the ⋮ menu, then **Reboot app**.

## Note
Free apps can go to sleep after a period without traffic. Check Streamlit's current terms.

`requirements.txt` pins the main packages, so a rebuild installs the same versions. Their own dependencies can still change.

On Linux (Streamlit Cloud and Docker), `requirements.txt` installs the CPU-only build of `torch` from PyTorch's own wheel page. The default Linux build adds several GB of CUDA packages that the CPU-only embedding model does not use. Only `torch` comes from that page; every other package still comes from PyPI. The embedding model (`all-MiniLM-L6-v2`, about 90 MB) downloads from Hugging Face on the first question after each restart, so that question is slower.
