# PubMed RAG

This folder contains the retrieval layer used by the LangGraph PubMed agent. It retrieves exact sentences for the Extractor; the Verifier checks quotes against the original abstracts, and this module does not call Claude or make scientific claims.

## Current retrieval contract

```python
retrieve_sentences(question, pmids, top_k=8)
```

Returns up to `top_k` exact sentence candidates:

```python
[
    {
        "pmid": "23821088",
        "text": "The exact original sentence.",
    }
]
```

The returned text must be a substring of the original abstract for the same PMID. It is never rewritten, trimmed, merged, paraphrased, or normalized.

`top_k=20` is a maximum, not an assertion that exactly 20 sentences exist or are relevant. The current implementation performs direct pgvector cosine-distance ranking. It does not rerank or filter candidates before output.

## Downstream contract

```text
Retriever: up to RAG_TOP_K exact sentences (default 20)
    -> Extractor
  -> Verifier
  -> Writer
```

There is no reranker or relevance threshold yet. If retrieval completes with zero candidates, the Extractor receives no abstracts; it does not silently fall back to the full abstracts. RAG is required by default: if the database URL is missing, the database cannot be reached, or embedding fails, the question fails with `RagUnavailableError`. Full-abstract fallback happens only when `RAG_REQUIRED=false` is set explicitly, for local work without a database. Separately, the Streamlit app has a developer-only **"Use RAG (dev)"** sidebar toggle (per browser session, on by default) that skips RAG on purpose, for with/without comparisons. See `docs/agent/05-streamlit-chatbot.md`.

## How the pieces fit together

```text
PubMed search
  -> PMID list
  -> get_abstract records
  -> exact sentence splitting
  -> local embeddings
  -> pgvector sentence index
  -> question embedding
  -> PMID-filtered top-k retrieval
    -> Extractor receives retrieved sentences
    -> Verifier checks quotes against original abstracts
    -> Writer uses verified claims
```

The RAG package itself has no dependency on an Anthropic API key. The complete agent pipeline uses the configured Anthropic models for extraction and writing.

## Files

- `rag.py`: sentence splitting, embedding, pgvector indexing, and PMID-filtered retrieval.
- `metrics.py`: precision@k, recall@k, exact-text rate, PMID scope, and source diversity metrics.
- `test_rag.py`: unit tests for exact text, offsets, metrics, and PMID filtering.
- `test_integration.py`: agent conversation and RAG fallback/evidence-selection contracts.
- `evaluate.py`: live PubMed plus pgvector retrieval evaluation runner.
- `docker-compose.yml`: local PostgreSQL 17 and pgvector container.
- `requirements.txt`: RAG-specific Python dependencies.
- `TEST-QUESTIONS.json`, in `docs/rag/`: shared broad and weak-evidence test questions.
- `CANDIDATE-RELEVANCE-LABELS.json`: human-reviewed direct/indirect/null/context labels for four questions.
- `runs/run_*.json`: timestamped raw PubMed and retrieval records for a test command.

## Retrieval strategy

The MVP uses sentence-level chunks:

1. Split an abstract into exact sentence spans.
2. Preserve character start/end offsets.
3. Embed each sentence with `all-MiniLM-L6-v2`.
4. Store the sentence, offsets, PMID, and embedding in PostgreSQL using pgvector.
5. Embed the question with the same model.
6. Restrict candidates to supplied PMIDs.
7. Rank by pgvector cosine distance and return top-$k$.

Current limitations:

- There are no overlapping chunks.
- It does not use two-sentence chunks.
- It does not use an LLM to rewrite or enrich chunks.
- It has no reranker.
- It has no per-PMID diversity limit.
- It does not expose a retrieval score in the public return contract.

## Local setup

Start pgvector:

```bash
cd src/rag
docker compose up -d
```

Configure the repository `.env`:

```text
RAG_DATABASE_URL=postgresql://pubmed:pubmed@127.0.0.1:5433/pubmed_rag
```

Install dependencies:

```bash
python3 -m venv src/rag/.venv
src/rag/.venv/bin/python -m pip install -r src/rag/requirements.txt
```

## Usage

```python
from rag import index_abstracts, retrieve_sentences

abstracts = {
    "23821088": {
        "pmid": "23821088",
        "abstract": "Home BP monitoring improved control at 12 months.",
    }
}

index_abstracts(abstracts)
results = retrieve_sentences(
    "Did telemonitoring improve blood pressure control?",
    ["23821088"],
    top_k=8,
)
```

## Tests

Unit tests:

```bash
src/rag/.venv/bin/python -m pytest -q src/rag/test_rag.py
```

Weak-evidence retrieval:

```bash
RAG_TEST_EMBEDDER=hashing src/rag/.venv/bin/python src/rag/evaluate.py --weak-only --top-k 20
```

All test questions:

```bash
RAG_TEST_EMBEDDER=hashing src/rag/.venv/bin/python src/rag/evaluate.py --top-k 20
```

The hashing embedder is a stable infrastructure fallback. The default is the SentenceTransformer embedder and should be used for final semantic-quality tests after MPS compatibility is resolved.

## Measured status

The fresh fallback-hash run (`docs/rag/runs/run_20261212_050806.json`) showed:

- Exact-text rate: 100%
- PMID scope: 100%
- BROAD-001: precision@20 0.35, recall@20 0.875
- BROAD-004: precision@20 0.20, recall@20 0.500
- WEAK-001: precision@20 0.15, recall@20 1.000
- WEAK-005: precision@20 0.05, recall@20 1.000
- Irrelevant or cross-domain sentences can rank highly

These are complete precision/recall measurements under the documented label policy. They validate the hashing-fallback retrieval implementation, not final SentenceTransformer semantic quality.

## Human relevance labeling

`CANDIDATE-RELEVANCE-LABELS.json` covers BROAD-001, BROAD-004, WEAK-001, and WEAK-005. Each question has 20 exact `(PMID, text)` entries and is marked `human_reviewed`.

The evaluator counts `direct`, `indirect`, and `null` as relevant; `context` is retained for interpretation but excluded from precision/recall relevance; `irrelevant` is not relevant.

## Still pending

- Stable SentenceTransformer quality test
- Relevance labels for the remaining broad and weak questions
- Reranking experiment
- Final retrieval candidate count
- Final downstream evidence count
- Sentence versus two-sentence chunk comparison
- Per-PMID diversity limits
- Weak-evidence fallback behavior
- Semantic-quality evaluation on the production SentenceTransformer model
- Full Claude Writer test
- Final-answer citation and unsupported-claim evaluation
- Databricks/Delta Lake migration decision