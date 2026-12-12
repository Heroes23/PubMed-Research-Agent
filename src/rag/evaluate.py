"""Evaluate RAG retrieval against the shared biomedical question set."""

import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import psycopg
from sklearn.feature_extraction.text import HashingVectorizer

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from rag import index_abstracts, retrieve_sentences
from rag.metrics import (
    exact_text_rate,
    pmid_scope_rate,
    precision_at_k,
    recall_at_k,
    unique_pmid_count,
)
from tools import get_abstract, search_pubmed

REQUEST_DELAY = 0.4
DATABASE_URL = "postgresql://pubmed:pubmed@127.0.0.1:5433/pubmed_rag"
MAX_ABSTRACTS = 8

TEST_QUESTIONS_PATH = ROOT / "docs" / "rag" / "TEST-QUESTIONS.json"
CANDIDATE_LABELS_PATH = ROOT / "docs" / "rag" / "CANDIDATE-RELEVANCE-LABELS.json"
RELEVANT_LABEL_TYPES = {"direct", "indirect", "null"}


def load_human_relevance_labels() -> dict[str, list[dict]]:
    """Load approved exact sentence labels and apply the retrieval relevance policy."""
    items = json.loads(CANDIDATE_LABELS_PATH.read_text(encoding="utf-8"))
    return {
        item["id"]: [
            label for label in item["labels"]
            if label.get("label_type") in RELEVANT_LABEL_TYPES
        ]
        for item in items
        if item.get("status") == "human_reviewed"
    }


def load_test_questions(category: str | None = None) -> list[dict]:
    """Load questions and normalized evaluator fields from the single test-set file."""
    items = json.loads(TEST_QUESTIONS_PATH.read_text(encoding="utf-8"))
    human_labels = load_human_relevance_labels()
    if category:
        items = [item for item in items if item.get("category") == category]

    return [
        {
            "name": item["id"].lower(),
            "question": item["question"],
            "queries": item["queries"],
            "relevant_sentences": human_labels.get(item["id"], []),
        }
        for item in items
    ]


def unique_search_pmids(queries: list[str]) -> tuple[list[str], list[dict]]:
    pmids: list[str] = []
    search_log = []
    for query in queries:
        found = search_pubmed.invoke({"query": query})
        time.sleep(REQUEST_DELAY)
        found = [str(pmid) for pmid in (found or [])]
        search_log.append({"query": query, "pmids": found})
        for pmid in found:
            if pmid not in pmids:
                pmids.append(pmid)
    return pmids, search_log


def fetch_abstracts(pmids: list[str]) -> dict:
    abstracts = {}
    for pmid in pmids[:MAX_ABSTRACTS]:
        record = get_abstract.invoke({"pmid": pmid})
        time.sleep(REQUEST_DELAY)
        if record and record.get("found") and record.get("abstract"):
            abstracts[pmid] = record
    return abstracts


def evaluate_question(item: dict, top_k: int = 10) -> dict:
    pmids, search_log = unique_search_pmids(item["queries"])
    abstracts = fetch_abstracts(pmids)

    if not abstracts:
        return {
            "name": item["name"],
            "question": item["question"],
            "search_log": search_log,
            "abstract_count": 0,
            "retrieved": [],
            "metrics": {
                "k": 0,
                "precision_at_k": None,
                "recall_at_k": None,
                "exact_text_rate": 0.0,
                "pmid_scope_rate": 0.0,
                "unique_pmid_count": 0,
            },
        }

    test_embedder = HashingEmbedder() if os.getenv("RAG_TEST_EMBEDDER") == "hashing" else None
    with psycopg.connect(DATABASE_URL) as connection:
        index_abstracts(abstracts, embedder=test_embedder, connection=connection)
        retrieved = retrieve_sentences(
            item["question"], list(abstracts), top_k=top_k,
            embedder=test_embedder, connection=connection
        )

    checked = []
    for result in retrieved:
        abstract = abstracts.get(result["pmid"], {}).get("abstract", "")
        checked.append({
            **result,
            "exact_text_in_abstract": result["text"] in abstract,
        })

    relevant = {
        (str(label["pmid"]), label["text"])
        for label in item.get("relevant_sentences", [])
    }
    k = min(top_k, len(checked))
    metrics = {
        "k": k,
        "precision_at_k": precision_at_k(checked, relevant, k) if relevant else None,
        "recall_at_k": recall_at_k(checked, relevant, k) if relevant else None,
        "exact_text_rate": exact_text_rate(checked, abstracts),
        "pmid_scope_rate": pmid_scope_rate(checked, set(abstracts)),
        "unique_pmid_count": unique_pmid_count(checked),
    }

    return {
        "name": item["name"],
        "question": item["question"],
        "search_log": search_log,
        "pmids_with_abstracts": list(abstracts),
        "abstract_count": len(abstracts),
        "retrieved": checked,
        "metrics": metrics,
    }


class HashingEmbedder:
    """Local 384-dimensional fallback embedder for evaluation on this macOS machine."""

    def __init__(self) -> None:
        self.vectorizer = HashingVectorizer(
            n_features=384,
            alternate_sign=False,
            norm="l2",
        )

    def encode(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        matrix = self.vectorizer.transform(texts)
        return [row.toarray()[0].tolist() for row in matrix]


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate PubMed RAG retrieval")
    parser.add_argument("--weak-only", action="store_true", help="Run only weak-evidence questions")
    parser.add_argument("--top-k", type=int, default=10, help="Number of candidate sentences to retrieve")
    args = parser.parse_args()

    category = "weak" if args.weak_only else "all"
    question_category = "weak" if args.weak_only else None
    questions = load_test_questions(question_category)

    report = {
        "category": category,
        "top_k": args.top_k,
        "embedding_model": (
            "hashing-fallback" if os.getenv("RAG_TEST_EMBEDDER") == "hashing"
            else "all-MiniLM-L6-v2"
        ),
        "claude_api_used": False,
        "questions": [evaluate_question(item, top_k=args.top_k) for item in questions],
    }

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output = Path(__file__).resolve().parent / f"evaluation-results_{timestamp}.json"
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")

    runs_dir = ROOT / "docs" / "rag" / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    run_output = runs_dir / f"run_{timestamp}.json"
    run_output.write_text(json.dumps(report, indent=2), encoding="utf-8")

    for result in report["questions"]:
        exact = sum(r["exact_text_in_abstract"] for r in result["retrieved"])
        metrics = result["metrics"]
        print(f"{result['name']}: {result['abstract_count']} abstracts, "
              f"{len(result['retrieved'])} retrieved, {exact} exact-text matches")
        print("  metrics:", json.dumps(metrics, sort_keys=True))
        for r in result["retrieved"][:5]:
            print(f"  PMID {r['pmid']}: {r['text']}")

    print(f"Report: {output}")


if __name__ == "__main__":
    main()
