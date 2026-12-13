# 07. Docker

**Status:** the container files are in the repo. A successful image build and container run have **not been confirmed**. The live Streamlit app does not use Docker.

All container files are in `src/agents/`, which is also the build context.

## Files
| File | Purpose |
|---|---|
| `dockerfile` | Steps to build the image |
| `.dockerignore` | Keeps `.env`, Git data and cache files out of the build |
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
docker build -t pubmed-research-agent src/agents
docker run --rm --env-file src/agents/.env -p 127.0.0.1:8501:8501 pubmed-research-agent
```

Secrets are passed in when the container runs. They are not built into the image. For `docker run --env-file`, do not put quotes around values.

## Image vs container
An **image** is the packaged app. A **container** is a running copy of it.
