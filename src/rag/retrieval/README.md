# Retrieval

This folder picks the abstract sentences most relevant to a question, so the Extractor reads those instead of full abstracts. Every sentence it returns is copied exactly from the abstract, which lets the Verifier check quotes word for word. It does not call Claude.

For the overview, status and next steps, see [`../README.md`](../README.md).

## How it works
1. Split each abstract into sentences, keeping their exact text and character offsets.
2. Embed each sentence with `all-MiniLM-L6-v2`, running locally on CPU.
3. Store the sentences and embeddings in PostgreSQL with pgvector (table `rag_sentences`, created automatically).
4. Embed the question with the same model.
5. Return up to `top_k` sentences closest to the question, only from the PMIDs the Searcher found.

```python
from rag import index_abstracts, retrieve_sentences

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
| `test_rag.py` | Unit tests for sentence splitting and the embedder cache |
| `test_integration.py` | Tests of how the agent pipeline uses RAG (`src/agents/retrieval.py`) |
| `docker-compose.yml` | Local PostgreSQL 17 with pgvector |
| `.env.example` | Local database URL |
| `requirements.txt` | Python packages for this folder |

## Settings
| Name | Purpose |
|---|---|
| `RAG_DATABASE_URL` | PostgreSQL connection URL (Supabase in production) |
| `RAG_TOP_K` | Maximum sentences per question (default `20`) |
| `RAG_REQUIRED` | Default `true`: if RAG cannot run, the question fails. Set `false` for local work without a database; the Extractor then reads the full abstracts and the answer says so |

Keep the Supabase URL in `.env` or the app's secrets only; never commit it.

## Run it locally
```bash
docker compose -f src/rag/retrieval/docker-compose.yml up -d
python3 -m venv src/rag/.venv
src/rag/.venv/bin/python -m pip install -r src/agents/requirements.txt
```
Then set `RAG_DATABASE_URL=postgresql://pubmed:pubmed@127.0.0.1:5433/pubmed_rag` in the repo-root `.env`. The agent's `requirements.txt` covers the code. For the tests and the evaluator, also run `src/rag/.venv/bin/python -m pip install pytest scikit-learn`.

## Test it
```bash
PYTHONPATH=src src/rag/.venv/bin/python -m pytest -q src/rag/retrieval
```
To test every RAG section at once, use `src/rag` as the path. To measure retrieval quality, see [`../evaluation/`](../evaluation/README.md).

## Current limits
- One sentence per chunk, with no overlap, so a finding split across two sentences can lose half.
- No reranking, relevance cut-off or per-abstract limit.
- Rows are never deleted, so the table only grows.
- The first question after a restart is slower while the embedding model loads (and downloads, on a fresh machine).
