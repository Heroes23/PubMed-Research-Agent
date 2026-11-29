# PubMed Research Agent

Planned agentic AI assistant that searches PubMed, reviews abstracts and writes cited summaries for healthcare research questions.

## Example Question

**What does research say about telehealth for managing high blood pressure?**

## How It Will Work

1. Turns the question into a PubMed search.
2. Finds studies and reads their abstracts.
3. Checks whether it has enough relevant evidence.
4. If not, changes the search and tries again, up to three searches in total.
5. Writes a short summary with PubMed citations.

```mermaid LR
question -> search PubMed -> read abstracts -> enough evidence?
                 ^                              |-- no, searches left: search again
                 |______________________________|
                                                |-- yes, or limit reached: cited summary
```

If it reaches the search limit without enough evidence, the summary says so.

## What the Summary Includes

- What the studies found
- Where their findings differ
- What is still unclear
- A note that only abstracts were reviewed

## Tools

| Tool | What it does |
|---|---|
| `search_pubmed` | Searches PubMed and returns matching article IDs |
| `get_abstract` | Gets an article's details and abstract, if available |

## Version 1 Scope

- One agent
- Up to three searches per question
- Command-line interface
- Abstracts only

## Planned Stack

Python, LangGraph, Anthropic's Claude and the PubMed E-utilities API

## Roadmap

- [ ] Build and test the two tools
- [ ] Connect the tools to the agent
- [ ] Add citations and handling for weak evidence
- [ ] Test 10-15 research questions
- [ ] Record a demo

## Evaluation Plan

- Does it find relevant studies?
- Does each cited abstract support its claim?
- Does it make unsupported claims?
- Does it say when the evidence is not enough?
- What are its latency and cost per question?

## Limitations

This is a research exploration tool. It does not diagnose, recommend treatment or perform a full systematic review. Abstracts do not tell the whole story, so check the full sources. Do not include patient information in questions.

This is an independent project. It is not affiliated with or endorsed by PubMed, NLM or NIH.
