# 07. Docker

**Status:** the image build and a database-backed RAG smoke test inside the container have been confirmed. The full interactive Streamlit container workflow has not been tested. The live Streamlit app does not use Docker.

Container files live in `src/agents/`. The build context must be the repository root because the Dockerfile copies both `src/agents/` and `src/rag/`.

## Files
| File | Purpose |
|---|---|
| `dockerfile` | Steps to build the image |
| `../../.dockerignore` | Keeps `.env`, Git data and cache files out of the repository-root build context |
| `docker-compose.yml` | Saves the run settings |

## What the dockerfile does
1. Starts from `python:3.11-slim`
2. Installs `requirements.txt` before copying code, so Docker can reuse that layer
3. Copies the agent folder to `/app/src/agents/`
4. Runs as a non-root user
5. Starts Streamlit on `$PORT`, or 8501 if not set

The container and the live app both run `src/agents/api.py`.

The conventional file name is `Dockerfile`, with a capital D.

## Commands
With Docker Desktop running, from the repo root:
```bash
docker compose -f src/agents/docker-compose.yml up --build
```
Open http://localhost:8501. Stop with `Ctrl+C`, then:
```bash
docker compose -f src/agents/docker-compose.yml down
```

Without Compose:
```bash
docker build -f src/agents/dockerfile -t pubmed-research-agent .
docker run --rm --env-file src/agents/.env -p 127.0.0.1:8501:8501 pubmed-research-agent
```

Secrets are passed in when the container runs. They are not built into the image. For `docker run --env-file`, do not put quotes around values.

RAG is required by default, and the `pgvector` host in `.env.example` exists only on the Compose network. Without Compose, set `RAG_DATABASE_URL` in `src/agents/.env` to a database the container can reach, or set `RAG_REQUIRED=false` to answer from full abstracts. Otherwise every question fails with "The evidence database is unavailable".

## Image vs container
An **image** is the packaged app. A **container** is a running copy of it.
