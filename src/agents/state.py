"""The shared state that every agent reads from and writes to."""

from typing import TypedDict


class PipelineState(TypedDict, total=False):
    question: str            # the user's question
    queries: list[str]       # PubMed queries the Searcher ran
    search_log: list[dict]   # [{"query": ..., "pmids": [...]}]
    abstracts: dict          # {pmid: {"pmid", "title", "abstract", ...}}
    extraction: dict         # raw Extractor output: claims, evidence_sufficient, gap_note
    verified: list[dict]     # claims that passed the Verifier
    rejected: list[dict]     # claims the Verifier dropped, with the reason
    answer: str              # final text shown to the user
    notes: list[str]         # short log lines for debugging
