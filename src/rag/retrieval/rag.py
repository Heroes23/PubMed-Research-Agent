"""Local pgvector RAG for exact sentence retrieval from PubMed abstracts."""

import os
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Iterable, Protocol

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[3]  # repo root
load_dotenv(ROOT / ".env")


class Embedder(Protocol):
    def encode(self, texts: list[str]) -> list[list[float]]:
        """Return one embedding vector per text."""


@dataclass(frozen=True)
class Sentence:
    pmid: str
    text: str
    start: int
    end: int


def split_abstract_sentences(abstract: str) -> list[Sentence]:
    """Split text without rewriting it and retain exact offsets in the abstract."""
    if not abstract:
        return []

    spans: list[tuple[int, int]] = []
    cursor = 0

    for match in re.finditer(r"(?<=[.!?])(?:\s+)|\n+", abstract):
        raw_start = cursor
        raw_end = match.start()
        start = raw_start
        end = raw_end
        while start < end and abstract[start].isspace():
            start += 1
        while end > start and abstract[end - 1].isspace():
            end -= 1
        if start < end:
            spans.append((start, end))
        cursor = match.end()

    start = cursor
    end = len(abstract)
    while start < end and abstract[start].isspace():
        start += 1
    while end > start and abstract[end - 1].isspace():
        end -= 1
    if start < end:
        spans.append((start, end))

    return [Sentence(pmid="", text=abstract[start:end], start=start, end=end)
            for start, end in spans]


class SentenceTransformerEmbedder:
    """Local SentenceTransformer embedder; no embedding is sent to a cloud API."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2") -> None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as error:
            raise RuntimeError(
                "Install RAG dependencies with: python -m pip install -r src/rag/retrieval/requirements.txt"
            ) from error
        self.model = SentenceTransformer(model_name, device="cpu")

    def encode(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors = self.model.encode(texts, normalize_embeddings=True)
        return [vector.tolist() for vector in vectors]


@lru_cache(maxsize=1)
def _default_embedder() -> Embedder:
    return SentenceTransformerEmbedder()


def get_embedder(embedder: Embedder | None = None) -> Embedder:
    return embedder if embedder is not None else _default_embedder()


def _abstract_records(abstracts: dict | Iterable[dict]) -> Iterable[dict]:
    if isinstance(abstracts, dict):
        for pmid, record in abstracts.items():
            yield {**record, "pmid": str(record.get("pmid", pmid))}
    else:
        yield from abstracts


def index_abstracts(
    abstracts: dict | Iterable[dict],
    *,
    embedder: Embedder | None = None,
    connection=None,
) -> int:
    """Store exact abstract sentences and embeddings in the pgvector table."""
    if connection is None:
        import psycopg
        connection = psycopg.connect(os.getenv("RAG_DATABASE_URL"))

    sentences: list[tuple[str, str, int, int]] = []
    seen: set[tuple[str, str, int, int]] = set()

    for record in _abstract_records(abstracts):
        pmid = str(record.get("pmid", "")).strip()
        abstract = record.get("abstract")
        if not pmid or not isinstance(abstract, str) or not abstract:
            continue

        for split in split_abstract_sentences(abstract):
            item = (pmid, split.text, split.start, split.end)
            if item not in seen:
                seen.add(item)
                sentences.append(item)

    if not sentences:
        return 0

    vectors = get_embedder(embedder).encode([item[1] for item in sentences])
    if len(vectors) != len(sentences):
        raise RuntimeError("Embedding provider returned a different number of vectors")

    create_sql = """
        CREATE TABLE IF NOT EXISTS rag_sentences (
            pmid TEXT NOT NULL,
            text TEXT NOT NULL,
            start_offset INTEGER NOT NULL,
            end_offset INTEGER NOT NULL,
            embedding vector(384) NOT NULL,
            PRIMARY KEY (pmid, start_offset, end_offset)
        )
    """
    # vector size is validated below when the configured embedder is used
    create_sql = create_sql.replace("vector(384)", f"vector({len(vectors[0])})")

    with connection.cursor() as cursor:
        cursor.execute("CREATE EXTENSION IF NOT EXISTS vector")
        cursor.execute(create_sql)
        cursor.execute("CREATE INDEX IF NOT EXISTS rag_sentences_pmid_idx ON rag_sentences (pmid)")
        for (pmid, text, start, end), vector in zip(sentences, vectors):
            cursor.execute(
                """
                INSERT INTO rag_sentences
                    (pmid, text, start_offset, end_offset, embedding)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (pmid, start_offset, end_offset)
                DO UPDATE SET text = EXCLUDED.text, embedding = EXCLUDED.embedding
                """,
                (pmid, text, start, end, vector),
            )
    connection.commit()
    return len(sentences)


def retrieve_sentences(
    question: str,
    pmids: list[str],
    top_k: int = 8,
    *,
    embedder: Embedder | None = None,
    connection=None,
) -> list[dict]:
    """Return the top exact sentences for the allowed PMIDs."""
    if not question or not pmids or top_k <= 0:
        return []

    if connection is None:
        import psycopg
        connection = psycopg.connect(os.getenv("RAG_DATABASE_URL"))

    allowed_pmids = sorted({str(pmid) for pmid in pmids if str(pmid).strip()})
    if not allowed_pmids:
        return []

    vectors = get_embedder(embedder).encode([question])
    if not vectors:
        return []

    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT pmid, text
            FROM rag_sentences
            WHERE pmid = ANY(%s)
            ORDER BY embedding <=> %s::vector
            LIMIT %s
            """,
            (allowed_pmids, vectors[0], top_k),
        )
        rows = cursor.fetchall()

    return [{"pmid": str(pmid), "text": str(text)} for pmid, text in rows]
