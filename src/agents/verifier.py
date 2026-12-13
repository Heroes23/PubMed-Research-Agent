"""Agent 3: Verifier (plain Python, no LLM).

For every claim from the Extractor:
1. The PMID must be one we actually retrieved.
2. The quote must appear word for word in that abstract.
3. Every number in the claim must appear in the quote.
4. Causal wording in the claim must also appear in the quote.

Claims failing 1 or 2 are dropped as "unsupported".
Claims failing 3 or 4 are kept as "partially_supported" with a flag.
Claims passing everything are "supported".

Note: this checks that the evidence is real and consistent with the claim.
It cannot judge whether a real quote has been interpreted correctly.
"""

import re
import unicodedata

from agents.state import PipelineState

CAUSAL_WORDS = [
    "cause", "causes", "caused", "causing",
    "leads to", "led to", "prevents", "prevented",
    "proves", "proven",
]
MIN_QUOTE_CHARS = 20
NUMBER_PATTERN = re.compile(r"\d+(?:\.\d+)?")


def normalize(text: str) -> str:
    """Lowercase, unify quotes and dashes, collapse whitespace."""
    text = unicodedata.normalize("NFKC", text or "")
    for old, new in {"‘": "'", "’": "'", "“": '"', "”": '"',
                     "–": "-", "—": "-", "−": "-"}.items():
        text = text.replace(old, new)
    return re.sub(r"\s+", " ", text).strip().lower()


def quote_in_abstract(quote: str, abstract: str) -> bool:
    """True if the quote (or each fragment split on '...') appears in the abstract."""
    quote_n = normalize(quote)
    abstract_n = normalize(abstract)
    fragments = [f.strip(" .") for f in re.split(r"\.\.\.|…", quote_n)]
    fragments = [f for f in fragments if f]
    if not fragments or sum(len(f) for f in fragments) < MIN_QUOTE_CHARS:
        return False
    return all(f in abstract_n for f in fragments)


def numbers_missing_from_quote(claim: str, quote: str) -> list[str]:
    quote_n = normalize(quote)
    missing = []
    for number in NUMBER_PATTERN.findall(claim):
        pattern = rf"(?<![\d.]){re.escape(number)}(?!\d)"
        if not re.search(pattern, quote_n):
            missing.append(number)
    return missing


def unsupported_causal_words(claim: str, quote: str) -> list[str]:
    claim_n, quote_n = normalize(claim), normalize(quote)
    return [
        w for w in CAUSAL_WORDS
        if re.search(rf"\b{re.escape(w)}\b", claim_n)
        and not re.search(rf"\b{re.escape(w)}\b", quote_n)
    ]


def verify_claim(claim: dict, abstracts: dict) -> dict:
    """Return the claim plus a label, flags and (if dropped) a rejection reason."""
    result = dict(claim)
    pmid = str(claim.get("pmid", "")).strip()
    result["pmid"] = pmid
    record = abstracts.get(pmid)

    if record is None:
        return {**result, "label": "unsupported",
                "rejected_because": "PMID was not retrieved"}
    if not quote_in_abstract(claim.get("quote", ""), record.get("abstract", "")):
        return {**result, "label": "unsupported",
                "rejected_because": "Quote not found word for word in the abstract"}

    flags = []
    missing = numbers_missing_from_quote(claim.get("claim", ""), claim["quote"])
    if missing:
        flags.append(f"Numbers in the claim are not in the quote: {', '.join(missing)}")
    causal = unsupported_causal_words(claim.get("claim", ""), claim["quote"])
    if causal:
        flags.append(f"Causal wording not in the quote: {', '.join(causal)}")

    result["title"] = record.get("title", "")
    result["flags"] = flags
    result["label"] = "partially_supported" if flags else "supported"
    return result


def verifier_node(state: PipelineState) -> dict:
    abstracts = state.get("abstracts", {})
    claims = state.get("extraction", {}).get("claims", [])

    verified, rejected = [], []
    for claim in claims:
        checked = verify_claim(claim, abstracts)
        (rejected if checked["label"] == "unsupported" else verified).append(checked)

    notes = list(state.get("notes", []))
    notes.append(f"verifier: {len(verified)} kept, {len(rejected)} dropped")
    return {"verified": verified, "rejected": rejected, "notes": notes}
