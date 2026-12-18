"""Retrieval quality metrics for exact PubMed sentence results."""


def precision_at_k(retrieved: list[dict], relevant: set[tuple[str, str]], k: int) -> float:
    """Fraction of the first k results that are relevant."""
    if k <= 0:
        return 0.0
    hits = sum((row["pmid"], row["text"]) in relevant for row in retrieved[:k])
    return hits / k


def recall_at_k(retrieved: list[dict], relevant: set[tuple[str, str]], k: int) -> float:
    """Fraction of labeled relevant sentences found in the first k results."""
    if not relevant:
        return 0.0
    returned = {(row["pmid"], row["text"]) for row in retrieved[:k]}
    return len(returned & relevant) / len(relevant)


def exact_text_rate(retrieved: list[dict], abstracts: dict) -> float:
    """Fraction of returned text that occurs exactly in the returned PMID's abstract."""
    if not retrieved:
        return 0.0
    exact = sum(
        row["text"] in abstracts.get(row["pmid"], {}).get("abstract", "")
        for row in retrieved
    )
    return exact / len(retrieved)


def pmid_scope_rate(retrieved: list[dict], allowed_pmids: set[str]) -> float:
    """Fraction of results whose PMID was in the allowed retrieval set."""
    if not retrieved:
        return 0.0
    in_scope = sum(str(row["pmid"]) in allowed_pmids for row in retrieved)
    return in_scope / len(retrieved)


def unique_pmid_count(retrieved: list[dict]) -> int:
    """Number of distinct source PMIDs in the returned set."""
    return len({str(row["pmid"]) for row in retrieved})
