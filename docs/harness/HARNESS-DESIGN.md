# Harness Design (Draft)

Status: first draft, December 16, 2026. Still being worked on.

## Goal

ResearchIQ should run inside the researcher's own Claude, connected through MCP, so their Claude plan pays for tokens instead of us. The harness is everything around the model that keeps answers accurate: the rules, tools, state and checks.

## The current harness

The pipeline in `src/agents/` already has all four parts:

| Part | Where it is now |
|---|---|
| Rules | System prompts in each agent, limits in `config.py` (3 searches, 8 abstracts, 8 claims) |
| Tools | `search_pubmed`, `get_abstract`, RAG retrieval |
| State | `PipelineState` in `state.py` |
| Checks | Verifier (quote, number and causal-word checks), Writer's PMID check, "cannot answer" path |

Flow: Searcher (Haiku) → RAG → Extractor (Sonnet) → Verifier (Python) → Writer (Sonnet)

## The problem

The pipeline makes 3 Claude calls per question on our API key. If we keep running it on our side, we still pay for every question, which is what the MCP plan is meant to avoid.

Testing the MCP server in Claude Code without the pipeline's rules showed what happens without a harness. Claude ran only 1 search, overstated the evidence, and never said "abstracts only" (see `docs/mcp/test-results.md` on the `meredith` branch). So we need the rules and checks, just not on our API key.

## Options

**A. Keep the pipeline on our side, behind one MCP tool** (`research(question)`)
- Easiest, because the pipeline already works.
- But we pay for every question's tokens, so it doesn't fit the business model.

**B. Move the reasoning into the user's Claude, and keep the checks as tools**
- A skill/plugin gives the user's Claude the workflow and rules: search, read, quote first, verify, write.
- The Verifier becomes an MCP tool. It's plain Python, so it costs no tokens and keeps the quote check.
- RAG becomes an MCP tool too.
- Fits the business model. The risk is that the user's Claude might not follow the steps as reliably as fixed code does.

**C. Mix of A and B**
- Claude does the thinking. Anything that must always happen, like verification, is a tool or is enforced by one. For example, the "write answer" step could require verified claims as input.

## Leaning toward

B or C. Claude does the reasoning on the user's plan, and the checks stay as code we control. Still need to test how reliably Claude follows the workflow.

## Open questions

- **PubMed limits:** if every user goes through one hosted MCP server, all requests come from us and share NCBI's limit. If tools run on the user's side, they don't. This depends on how Ayaan hosts it.
- **RAG costs:** the database and embeddings cost money no matter where Claude runs. Who hosts it?
- **Citation intelligence:** what new tools are needed? For example, finding papers that cite a study. NCBI's elink may do this; still to check.
- **Paid databases:** separate research task, see the database write-up (coming).
- **Split with Ayaan:** I define what each tool does and the workflow; he builds and hosts the server?

## Next steps

1. Write down the workflow as a skill (step-by-step rules).
2. List the tools needed and what each takes and returns.
3. Test how closely Claude follows the workflow on the test questions, compared with the current pipeline.
4. Go over the open questions at the January 3 meeting.
