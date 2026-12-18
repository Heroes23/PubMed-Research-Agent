# RAG

RAG picks the abstract sentences most relevant to a question, so the Extractor reads a focused set instead of full abstracts. It has been live in the app since December 14, 2026 (PR #4).

## Where it sits
```text
Searcher → RAG → Extractor → Verifier → Writer
```
- RAG runs only when the Searcher found abstracts. With none, the Writer says there is not enough evidence, without calling Claude.
- The Extractor reads up to `RAG_TOP_K` retrieved sentences (default 20). The Verifier still checks every quote against the full abstract.
- RAG is required by default. If the database or embedding step fails, the question fails with "The evidence database is unavailable", and the full error goes to the app logs.

The pipeline step that calls this folder is `src/agents/retrieval.py`.

## Sections
Each folder has its own README.

| Folder | What it holds |
|---|---|
| [`retrieval/`](retrieval/README.md) | The sentence retrieval the app uses: code, local database, settings, setup and tests |
| [`evaluation/`](evaluation/README.md) | The retrieval evaluator, metrics, test questions, relevance labels and run reports |
| [`comparison/`](comparison/README.md) | The live-app comparison of answers with and without RAG |
| [`indicator/`](indicator/README.md) | The evidence caption under each answer and the developer-only "Use RAG (dev)" toggle |

Run every RAG test from the repo root with `PYTHONPATH=src src/rag/.venv/bin/python -m pytest -q src/rag` (setup in [`retrieval/`](retrieval/README.md#run-it-locally)).

## Status
**Done**
- Exact-sentence retrieval with pgvector: local Docker for development, Supabase in production
- Connected to the pipeline and the live app, with query and connection timeouts
- Evidence caption under each answer, and a developer-only "Use RAG (dev)" toggle (PR #5)
- Unit and integration tests, an evaluator, and human relevance labels for four questions

**Not done**
- Reranking, overlapping chunks or a per-abstract limit
- A quality test with the real embedding model (the retrieval test used a simple fallback)
- Cleanup of old rows: the `rag_sentences` table only grows

## Results so far
- **Retrieval test (December 12):** every sentence was word for word and from the right PMID, and recall was mostly high, but many retrieved sentences were off-topic (low precision). See [`evaluation/`](evaluation/README.md#results-december-12).
- **Production comparison (December 17):** RAG did not clearly help. Answers without RAG were more complete and about 4 seconds faster, and an AI reviewer judged them better on 5 of 6 questions. See [`comparison/`](comparison/README.md).

## Next steps
1. **Weak-evidence behavior:** decide how answers handle no, indirect, null and insufficient evidence. The first sentence should say whether the exact question is answered.
2. **Brand vs generic drug names** (e.g. Lipfendra / enlicitide): check whether the Searcher or RAG drops the brand name.
3. **Keep key findings in the top results:** try a bigger top-k, overlapping or two-sentence chunks, a minimum per abstract, and hybrid keyword plus embedding search. Reranking opens a separate choice: retrieve wide (e.g. 50), rerank, and send the Extractor only the best 5 to 20. Re-run the comparison questions to measure each change.
4. **Database upkeep:** delete or expire old rows, and move table setup out of the request path.
