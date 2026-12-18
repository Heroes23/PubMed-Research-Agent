# Evaluation

Measures retrieval alone: does RAG return the sentences a person labelled relevant? Uses live PubMed and the local Docker database ([setup](../retrieval/README.md#run-it-locally)); no Claude calls.

```bash
RAG_TEST_EMBEDDER=hashing src/rag/.venv/bin/python src/rag/evaluation/evaluate.py --top-k 20
```
`--top-k` defaults to 10; `--weak-only` runs the weak-evidence questions; `RAG_TEST_EMBEDDER=hashing` uses a simple keyword embedder. Reports go to `runs/`.

- **Precision@k:** relevant sentences returned ÷ k.
- **Recall@k:** relevant sentences returned ÷ all sentences labelled relevant.

## Results (December 12)
Top 20, keyword embedder, four labelled questions (`runs/run_20261212_050806.json`).

| Question | Precision@20 | Recall@20 |
|---|---:|---:|
| BROAD-001 | 0.35 | 0.875 |
| BROAD-004 | 0.20 | 0.500 |
| WEAK-001 | 0.15 | 1.000 |
| WEAK-005 | 0.05 | 1.000 |

Every sentence was exact and from the right PMID, but many were off-topic. Labels cover 20 candidate sentences per question, so recall counts only known relevant sentences. These numbers test the plumbing, not final quality.
