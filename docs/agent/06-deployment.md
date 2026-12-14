# 06. Deployment

## Settings and secrets
| Name | Purpose |
|---|---|
| `ANTHROPIC_API_KEY` | Calls Claude |
| `APP_ACCESS_CODE` | Unlocks the chat |
| `DAILY_LIMIT` | Questions allowed per day |
| `RAG_DATABASE_URL` | PostgreSQL connection URL for the pgvector RAG index |
| `RAG_TOP_K` | Maximum retrieved evidence sentences per question (default `20`) |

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

The RAG database is separate from Streamlit Community Cloud. Provision an externally reachable PostgreSQL database with the pgvector extension enabled, use a database role that can create and update `rag_sentences`, and require TLS for the connection. Put its connection URL in Streamlit Secrets; never commit the real URL. The app creates and updates the sentence table as questions are answered. If `RAG_DATABASE_URL` is missing or the database cannot be reached, the app continues with full abstracts instead, so deployment alone does not enable RAG.

## Run locally
From the repo root:
```bash
conda activate zaed_sessions_11
python -m pip install -r src/agents/requirements.txt
python -m streamlit run src/agents/api.py
```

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
- Add `RAG_DATABASE_URL` and `RAG_TOP_K` to Secrets after provisioning the pgvector database. Verify the database accepts connections from the app and that the `vector` extension is installed.
- After changing secrets, reboot the app if it still uses old values.

## Update the live app
```bash
git add <changed files>
git commit -m "Describe the change"
git push
```

## Note
Free apps can go to sleep after a period without traffic. Check Streamlit's current terms.

`requirements.txt` pins the main packages, so a rebuild installs the same versions. Their own dependencies can still change.
