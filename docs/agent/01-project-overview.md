# 01. Project Overview

## Goal
Take a healthcare research question, find studies on PubMed, read their abstracts and write a summary that cites PubMed IDs (PMIDs).

## What was built
- Two LangChain tools for the PubMed E-utilities API
- A LangGraph agent that uses Claude, with a limit of 3 searches per question
- A Python check on cited PMIDs
- A four-step multi-agent pipeline (command line)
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
| `src/agents/tools.py` | PubMed tools |
| `src/agents/agent.py` | LangGraph agent and command-line run |
| `src/agents/citations.py` | Citation check |
| `src/agents/api.py` | Streamlit chatbot, used by the live app and Docker |
| `src/agents/requirements.txt` | Python packages, with pinned versions |
| `src/agents/dockerfile`, `.dockerignore`, `docker-compose.yml` | Container setup |
| `src/agents/.env` | Local secrets, never committed |
| `src/agents/.gitignore` | Files git skips in this folder |

**Note on names:** despite its name, `api.py` is **not** a web API. It holds the Streamlit app. A FastAPI version was drafted during the build, but it is not in the current code.

Everything this agent needs to run is in `src/agents/`, so other agents can have their own folders.

## Multi-agent pipeline
A second way to answer a question. It runs from the command line; the chatbot does not use it.

```text
searcher -> extractor -> verifier -> writer
    |__ no abstracts found _______________^
```

| File | Purpose |
|---|---|
| `run.py` | Runs one question and saves the run to `data/runs/` |
| `graph.py` | Connects the steps |
| `searcher.py` | Claude plans up to 3 queries; Python fetches up to 8 abstracts, taking from each query in turn |
| `extractor.py` | Claude returns up to 8 claims, each with a quote and PMID |
| `verifier.py` | Python checks each quote and PMID against the retrieved abstracts |
| `writer.py` | Claude writes the answer from verified claims only |
| `state.py`, `config.py` | Shared state, models and limits |

From the repo root:
```bash
python src/agents/run.py "Does telehealth help manage hypertension?"
```
A failed PubMed request is skipped. The run stops with an error if every search, or every abstract request, fails.

The verifier confirms that a quote is real. It cannot judge whether the quote was interpreted correctly.

## Stack
Python, LangChain, LangGraph, Anthropic's Claude (`claude-haiku-5-5`, plus `claude-sonnet-5-5` in the pipeline), PubMed E-utilities, Streamlit, Docker.

## Version 1 scope
Version 1 was one agent, abstracts only and no vector database. It started as a command-line tool and then gained a chat page. The multi-agent pipeline came later.
