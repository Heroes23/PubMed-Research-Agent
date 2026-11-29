# PubMed Research Agent: Project Docs

An agentic AI chatbot that searches PubMed, reads abstracts and writes summaries with PubMed citations.

**Live app:** https://pubmedresearchagent01.streamlit.app/ (access code required)

These docs describe the project as of November 28, 2026.

| Doc | What it covers |
|---|---|
| [01 Project overview](01-project-overview.md) | Goal, architecture, files and stack |
| [02 PubMed tools](02-pubmed-tools.md) | `search_pubmed` and `get_abstract` |
| [03 LangGraph agent](03-langgraph-agent.md) | Tool calling, the agent loop and the search limit |
| [04 Citation check](04-citation-check.md) | What the check verifies and what it does not |
| [05 Streamlit chatbot](05-streamlit-chatbot.md) | Chat page, memory and usage limits |
| [06 Deployment](06-deployment.md) | Running locally and on Streamlit Community Cloud |
| [07 Docker](07-docker.md) | Container files and commands |
| [08 Troubleshooting](08-troubleshooting.md) | Problems hit during the build |
| [09 Testing and next steps](09-testing-and-next-steps.md) | Results, known issues and the to-do list |

> Research information only, not medical advice. This is an independent project, not affiliated with or endorsed by PubMed, NLM or NIH.
