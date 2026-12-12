# RAG Retrieval Test Report

## Test configuration

- Date: 2026-12-12
- Branch: `lujayn/rag-pipeline`
- Embedding model: deterministic hashing fallback
- pgvector: healthy local PostgreSQL container
- PostgreSQL version: pg17 via `pgvector/pgvector:pg17`
- Candidate `top_k` values tested: 8, 20
- Fresh all-question run: `runs/run_20261212_050806.json`
- Earlier fallback runs: `runs/run_20261212_032445.json`, `runs/run_20261212_042522.json`
- Claude API key used: no

## Relevance policy

The four labeled questions have all 20 returned candidates classified and approved as `human_reviewed`:

- Relevant: `direct`, `indirect`, `null`
- Not relevant: `irrelevant`
- `context` is preserved for interpretation but excluded from precision/recall relevance.

This policy is implemented in `src/rag/evaluate.py`.

## Question-set summary

| Question ID | Retrieved | Exact-text | PMID scope | Human labels | Precision@20 | Recall@20 | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| BROAD-001 | 20 | 20/20 | 100% | 20 checked | 0.35 | 0.875 | Measured with hashing fallback |
| BROAD-004 | 20 | 20/20 | 100% | 20 checked | 0.20 | 0.500 | Measured with hashing fallback |
| WEAK-001 | 20 | 20/20 | 100% | 20 checked | 0.15 | 1.000 | Measured with hashing fallback |
| WEAK-005 | 20 | 20/20 | 100% | 20 checked | 0.05 | 1.000 | Measured with hashing fallback |
| BROAD-002/BROAD-003/WEAK-002/WEAK-003/WEAK-004 | — | — | — | Pending | N/A | N/A | Not in the four labeled sets |

The fresh run retrieved 20 exact sentences for each measurable question. Exact-text and PMID-scope rates were $100\%$.

Precision and recall are now complete under the documented relevance policy for these four labels. They remain fallback-hash measurements, not final semantic-quality results, because the final `all-MiniLM-L6-v2` run is still pending stable CPU/MPS execution.

## Fresh run observations

- BROAD-001 achieved precision 0.35 and recall 0.875.
- BROAD-004 achieved precision 0.20 and recall 0.500.
- WEAK-001 achieved precision 0.15 and recall 1.000.
- WEAK-005 achieved precision 0.05 and recall 1.000.
- WEAK-002 returned no abstracts, so it remains a no-evidence case.
- WEAK-005 ranked many unrelated OSA passages before or alongside the pregnancy hypertension null result.
- $k=20$ behavior is useful for recall measurement but is not evidence that all 20 sentences should be sent downstream.

## Retrieval interpretation

- `k=20` requests up to 20 direct pgvector sentence candidates.
- It does not guarantee exactly 20 results or rerank candidates.
- The measured precision values are low for weak and broad questions that include many contextual or irrelevant passages.
- A reranker or relevance filter should be tested before sending all candidates to the Extractor.

The proposed downstream architecture remains pending testing:

```text
20–50 first-stage candidates
  -> rerank/filter
  -> 5–8 evidence candidates
  -> Extractor
```

## Tests completed

- Six unit tests pass.
- Human relevance policy and label status are implemented in the evaluator.
- The fresh live run passed exact-text and PMID-scope checks.
- JSON question, label, and run files validate as JSON.
- Candidate label coverage is complete for the four measured questions.

## Tests and decisions pending

- Run stable CPU `all-MiniLM-L6-v2` retrieval and compare against the hashing fallback.
- Expand human labels beyond the four currently covered questions.
- Test reranking and 5–8 candidate downstream limits.
- Compare $k=8$, $k=20$, and $k=50$ initial retrieval.
- Test sentence versus adjacent two-sentence chunks.
- Test per-PMID diversity limits.
- Test Extractor quote quality and Verifier exact-quote matching.
- Test Writer citations and unsupported-claim handling.
- Decide weak-evidence behavior for no evidence, indirect evidence, null evidence, and insufficient evidence.

## Pending design decisions

- Reranking: not implemented.
- Initial retrieval candidate count: 20 tested; 50 remains pending.
- Final evidence candidate count: proposed 5–8; decision pending.
- Chunk strategy: single exact sentences implemented; adjacent sentences undecided.
- Per-PMID limit: not implemented.
