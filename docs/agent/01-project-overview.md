# 01. Project Overview

## Goal
Take a healthcare research question, find studies on PubMed, read their abstracts and write a summary that cites PubMed IDs (PMIDs).

## What was built
- Two LangChain tools for the PubMed E-utilities API
- A LangGraph agent that uses Claude, with a limit of 3 searches per question
- A Python check on cited PMIDs
- A Streamlit chatbot with follow-up questions and an access code
- A deployment on Streamlit Community Cloud
- Docker and Docker Compose files

## Architecture
```text
User -> Streamlit chat (api.py) -> LangGraph agent (agent.py) <-> Claude
                                          |
                                          v
                                  tools (tools.py) <-> PubMed E-utilities

Summary -> citation check (citations.py) -> chat page
```

## Files
| File | Purpose |
|---|---|
| `src/tools.py` | PubMed tools |
| `src/agent.py` | LangGraph agent and command-line run |
| `src/citations.py` | Citation check |
| `src/api.py` | Streamlit chatbot used by the live app |
| `src/app.py` | Copy of the Streamlit chatbot used by Docker |
| `requirements.txt` | Python packages |
| `dockerfile`, `.dockerignore`, `docker-compose.yml` | Container setup |

**Note on names:** despite its name, `api.py` is **not** a web API. It holds the Streamlit app. A FastAPI version was drafted during the build, but it is not in the current code.

**Keep in mind:** `api.py` and `app.py` currently differ only by whitespace. An edit to one does not change the other.

## Stack
Python, LangChain, LangGraph, Anthropic's Claude (`claude-haiku-5-5`), PubMed E-utilities, Streamlit, Docker.

## Version 1 scope
One agent, abstracts only, no vector database and no multi-agent setup. The project started as a command-line tool and then gained a chat page.
