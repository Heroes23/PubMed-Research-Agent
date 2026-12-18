# RAG

RAG picks the abstract sentences most relevant to a question, so the Extractor reads a focused set instead of full abstracts. It has been live in the app since December 14, 2026 (PR #4). The code is in `src/rag/` (retrieval) and `src/agents/retrieval.py` (the pipeline step); setup and usage are in [`src/rag/README.md`](../../src/rag/README.md).

## Where it sits
```text
Searcher → RAG → Extractor → Verifier → Writer
```
- RAG runs only when the Searcher found abstracts. With none, the Writer says there is not enough evidence, without calling Claude.
- The Extractor reads up to `RAG_TOP_K` retrieved sentences (default 20). The Verifier still checks every quote against the full abstract.
- RAG is required by default. If the database or embedding step fails, the question fails with "The evidence database is unavailable", and the full error goes to the app logs.

## Status
**Done**
- Exact-sentence retrieval with pgvector: local Docker for development, Supabase in production
- Connected to the pipeline and the live app, with query and connection timeouts
- Evidence caption under each answer, and a developer-only "Use RAG (dev)" toggle (PR #5)
- Unit and integration tests, an evaluator, and human relevance labels for four questions

**Not done**
- Reranking, overlapping chunks or a per-abstract limit
- A quality test with the real embedding model (the retrieval test below used a simple fallback)
- Cleanup of old rows: the `rag_sentences` table only grows

## Results so far

### Retrieval test (December 12)
Local pgvector, top 20 sentences, a simple keyword-based fallback embedder, and four questions labelled by hand, where direct, indirect and null sentences count as relevant (`runs/run_20261212_050806.json`).

| Question | Precision@20 | Recall@20 |
|---|---:|---:|
| BROAD-001 | 0.35 | 0.875 |
| BROAD-004 | 0.20 | 0.500 |
| WEAK-001 | 0.15 | 1.000 |
| WEAK-005 | 0.05 | 1.000 |

- **Precision@20:** of the 20 sentences returned, the share labelled relevant (relevant sentences returned ÷ 20).
- **Recall@20:** of the sentences labelled relevant for that question, the share that appeared in the top 20 (relevant sentences returned ÷ all sentences labelled relevant).

The labels cover a hand-labelled set of 20 candidate sentences per question, not every sentence in the abstracts. So recall shows how many of the known relevant sentences came back, not whether anything else relevant was missed. On the weak-evidence questions, few relevant sentences exist, so retrieval found all of them (recall 1.000), surrounded by off-topic ones (low precision).

Every sentence was word for word and from the right PMID. A reranker is worth testing to push off-topic sentences down. These numbers test the plumbing, not final quality.

### Production comparison (December 17)
Six questions (two broad, three weak-evidence, one very specific) were each asked once in the live app, with and without RAG, using the dev toggle. **RAG did not clearly help:**
- Quotes were equally accurate, and neither version had factual errors.
- RAG answers were less complete: three times they missed the most relevant evidence, including the main trial result on the very specific question.
- RAG was about 4 seconds slower per answer (32 s vs 28 s).
- In a comparison by an AI reviewer, the answer without RAG was better on 5 of 6 questions.

Full answers and review notes: [`PRODUCTION-TEST-LOG.md`](PRODUCTION-TEST-LOG.md).

## Files in this folder
| File | Purpose |
|---|---|
| `TEST-QUESTIONS.json` | Shared test questions and PubMed queries |
| `CANDIDATE-RELEVANCE-LABELS.json` | Hand-labelled relevance for four questions |
| `runs/` | Raw evaluator reports |
| `PRODUCTION-TEST-LOG.md` | Live-app comparison: baseline, with RAG, without RAG |

## Next steps
1. **Weak-evidence behavior:** decide how answers handle no, indirect, null and insufficient evidence. The first sentence should say whether the exact question is answered.
2. **Brand vs generic drug names** (e.g. Lipfendra / enlicitide): check whether the Searcher or RAG drops the brand name.
3. **Keep key findings in the top results:** try a bigger top-k, overlapping or two-sentence chunks, a minimum per abstract, and hybrid keyword plus embedding search. Reranking opens a separate choice: retrieve wide (e.g. 50), rerank, and send the Extractor only the best 5 to 20. Re-run the comparison questions to measure each change.
4. **Database upkeep:** delete or expire old rows, and move table setup out of the request path.

