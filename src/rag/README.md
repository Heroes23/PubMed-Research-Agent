# RAG Retrieval

This folder picks the abstract sentences most relevant to a question, so the Extractor reads those instead of full abstracts. Every sentence it returns is copied exactly from the abstract, which lets the Verifier check quotes word for word. It does not call Claude.

For status, test results and next steps, see [`docs/rag/RAG.md`](../../docs/rag/RAG.md).

## How it works
1. Split each abstract into sentences, keeping their exact text and character offsets.
2. Embed each sentence with `all-MiniLM-L6-v2`, running locally on CPU.
3. Store the sentences and embeddings in PostgreSQL with pgvector (table `rag_sentences`, created automatically).
4. Embed the question with the same model.
5. Return up to `top_k` sentences closest to the question, only from the PMIDs the Searcher found.

```python
index_abstracts(abstracts)                       # store sentences and embeddings first
retrieve_sentences(question, pmids, top_k=20)
# -> [{"pmid": "23821088", "text": "The exact original sentence."}, ...]
```

The text is never rewritten. `top_k` is a maximum (the function's default is 8; the app passes `RAG_TOP_K`, default 20), and there is no reranking or relevance cut-off.

In the app, `src/agents/retrieval.py` runs this between the Searcher and the Extractor.

## Files
| File | Purpose |
|---|---|
| `rag.py` | Sentence splitting, embedding, indexing and retrieval |
| `metrics.py` | Precision@k, recall@k, exact-text rate, PMID scope |
| `evaluate.py` | Runs the test questions against live PubMed and saves a report |
| `test_rag.py`, `test_integration.py` | Unit tests, and tests of how the agent uses RAG |
| `docker-compose.yml` | Local PostgreSQL 17 with pgvector |
| `requirements.txt` | Python packages for this folder |

## Settings
| Name | Purpose |
|---|---|
| `RAG_DATABASE_URL` | PostgreSQL connection URL (Supabase in production) |
| `RAG_TOP_K` | Maximum sentences per question (default `20`) |
| `RAG_REQUIRED` | Default `true`: if RAG cannot run, the question fails. Set `false` for local work without a database; the Extractor then reads the full abstracts and the answer says so |

Keep the Supabase URL in `.env` or the app's secrets only; never commit it.

The Streamlit sidebar also has a developer-only **"Use RAG (dev)"** toggle for comparing answers with and without RAG. See [`docs/agent/05-streamlit-chatbot.md`](../../docs/agent/05-streamlit-chatbot.md).

## Run it locally
```bash
docker compose -f src/rag/docker-compose.yml up -d
python3 -m venv src/rag/.venv
src/rag/.venv/bin/python -m pip install -r src/agents/requirements.txt
```
Then set `RAG_DATABASE_URL=postgresql://pubmed:pubmed@127.0.0.1:5433/pubmed_rag` in the repo-root `.env`. The agent's `requirements.txt` covers the code. For the tests and the evaluator, also run `src/rag/.venv/bin/python -m pip install pytest scikit-learn`.

## Test it
```bash
PYTHONPATH=src src/rag/.venv/bin/python -m pytest -q src/rag
RAG_TEST_EMBEDDER=hashing src/rag/.venv/bin/python src/rag/evaluate.py --top-k 20
```
The evaluator searches live PubMed and always uses the local Docker database, not `RAG_DATABASE_URL`. `--top-k` defaults to 10, and `--weak-only` runs only the weak-evidence questions. `RAG_TEST_EMBEDDER=hashing` swaps in a simple keyword-based embedder for infrastructure tests. Reports are saved to `docs/rag/runs/`, with a copy in `src/rag/evaluation-results_<timestamp>.json`.

## Current limits
- One sentence per chunk, with no overlap, so a finding split across two sentences can lose half.
- No reranking, relevance cut-off or per-abstract limit.
- Rows are never deleted, so the table only grows.
- The first question after a restart is slower while the embedding model loads (and downloads, on a fresh machine).
