# RAG

## Summary

This branch adds a local sentence-level RAG retrieval layer for PubMed abstracts. It uses PostgreSQL with pgvector, a local embedding model, and exact source-text offsets. It is isolated from the MCP, LangGraph, Streamlit, and shared PubMed tool implementations.

The requested end state is:

```text
question + PMID list
  -> split abstracts into exact sentences
  -> embed and index sentences
  -> filter and rank sentences for those PMIDs
  -> return exact sentence text with PMID
  -> Extractor proposes quote-based claims
  -> Verifier checks quotes against abstracts
  -> Writer creates the answer
```

## Current status

Implemented:

- Exact sentence splitting with character offsets.
- Local `all-MiniLM-L6-v2` embedding provider.
- PostgreSQL/pgvector Docker setup.
- Sentence, PMID, offset, and embedding storage.
- PMID-filtered pgvector retrieval.
- Public retrieval output limited to `pmid` and exact `text`.
- Unit tests for sentence offsets, exact text, metrics, and PMID scope.
- Shared broad and weak test-question JSON.
- Live PubMed plus pgvector evaluation script.
- Weak-evidence test report.

Not integrated:

- Extractor integration.
- Verifier integration.
- Writer integration.
- MCP server integration.
- Streamlit/UI integration.
- Databricks/Delta Lake storage.
- A reranker.

No shared files outside `src/rag/` and `docs/rag/` are required for this MVP.

## Files

### Implementation

- `src/rag/rag.py`: sentence splitting, embedder adapters, pgvector schema/index creation, indexing, retrieval, and result formatting.
- `src/rag/metrics.py`: precision@k, recall@k, exact-text rate, PMID scope, and unique-PMID metrics.
- `src/rag/__init__.py`: public RAG package exports.
- `src/rag/docker-compose.yml`: local PostgreSQL 17/pgvector service.
- `src/rag/requirements.txt`: pgvector, psycopg, SentenceTransformers, dotenv, and test dependencies.
- `src/rag/.env.example`: local database URL example.

### Evaluation

- `src/rag/test_rag.py`: unit tests for source-text integrity and retrieval metrics.
- `src/rag/evaluate.py`: searches PubMed, fetches abstracts, indexes sentences, retrieves top-$k$, and writes a run report.
- `docs/rag/TEST-QUESTIONS.json`: broad and weak-evidence questions, queries, and relevance-label placeholders.
- `docs/rag/TEST-REPORT.md`: measured test summary and decisions remaining after testing.
- `docs/rag/RAG.md`: this branch description.
- `docs/rag/CANDIDATE-RELEVANCE-LABELS.json`: human-reviewed labels for four questions.
- `docs/rag/runs/run_*.json`: timestamped raw PubMed searches, abstracts, retrieved sentences, and metrics.

## Embedding and retrieval

The default embedder is `all-MiniLM-L6-v2`, running locally on CPU. The evaluator exposes a deterministic hashing embedder fallback so infrastructure tests can run when Apple MPS/PyTorch is unstable.

Chunk strategy:

- Chunk unit: one sentence.
- Overlap: none.
- LLM chunk enrichment: none.
- Stored metadata: PMID, exact text, character offsets.
- Initial ranking: pgvector cosine distance.
- Candidate restriction: supplied PMIDs only.
- Reranking: not implemented.

`top_k=20` means a maximum of 20 returned sentence candidates, not exactly 20 and not an answer to the question. The public result currently contains only `pmid` and exact `text`; it is direct vector ranking and has no reranking step.

This is intentionally minimal. It gives the strongest exact-text guarantee and makes it possible to test retrieval without agent or MCP changes.

## Database

The local URL is an example for each laptop:

```text
postgresql://pubmed:pubmed@127.0.0.1:5433/pubmed_rag
```

Docker publishes PostgreSQL on `127.0.0.1:5433`. Each contributor runs an independent local database. A shared hosted URL will be a separate future configuration and must not be committed.

## Testing

Unit tests:

```bash
src/rag/.venv/bin/python -m pytest -q src/rag/test_rag.py
```

Live weak-question retrieval:

```bash
RAG_TEST_EMBEDDER=hashing src/rag/.venv/bin/python src/rag/evaluate.py --weak-only --top-k 20
```

All questions:

```bash
RAG_TEST_EMBEDDER=hashing src/rag/.venv/bin/python src/rag/evaluate.py --top-k 20
```

The weak $k=8$ and $k=20$ fallback-hash runs showed:

- Exact-text rate: 100%
- PMID scope: 100%
- WEAK-002 found no abstracts.
- $k=20$ mostly added lower-ranked passages without changing the observed unique-PMID coverage.
- Off-topic and mixed-domain sentences still appeared in results.
- Precision@k and recall@k remain pending until approved relevant sentences are finalized.

These results test infrastructure and exact-text integrity. They do not measure final SentenceTransformer semantic quality or downstream Claude output quality.

## Human relevance labels

`CANDIDATE-RELEVANCE-LABELS.json` covers four questions and contains 20 exact `(PMID, text)` entries for each: BROAD-001, BROAD-004, WEAK-001, and WEAK-005. All four sets are marked `human_reviewed` and contain no `unreviewed` entries.

The implemented retrieval relevance policy is:

- `direct`, `indirect`, and `null` count as relevant.
- `context` is preserved but does not count as an answer sentence for precision/recall.
- `irrelevant` does not count as relevant.

Fresh run `run_20261212_050806.json` produced hashing-fallback precision/recall for these four questions:

- BROAD-001: precision $0.35$, recall $0.875$
- BROAD-004: precision $0.20$, recall $0.500$
- WEAK-001: precision $0.15$, recall $1.000$
- WEAK-005: precision $0.05$, recall $1.000$

These are complete measured values under the documented label policy, but they remain fallback-hash results rather than final semantic-embedding quality. SentenceTransformer retrieval remains pending a stable CPU/MPS test.

## Future work

- Approve relevant sentences for every broad and weak question.
- Run a stable local SentenceTransformer comparison.
- Compare $k=8$, $k=20$, and $k=50$ retrieval.
- Add reranking and compare against vector-only ranking.
- Decide whether reranking is sufficient or whether 5–8 candidate passages should be selected by a separate policy.
- Test sentence versus adjacent two-sentence chunks.
- Add per-PMID limits and result diversity.
- Add weak-evidence behavior: no evidence, indirect evidence, null evidence, and insufficient evidence.
- Test Extractor quote quality.
- Test Verifier exact-quote behavior.
- Test Writer final answers and unsupported-citation claims.
- Integrate RAG with the agent only after shared contracts are approved.
- Decide whether Azure PostgreSQL/pgvector or Databricks/Delta Lake becomes the production backend.
