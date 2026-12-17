"""The shared state that every agent reads from and writes to."""

from typing import TypedDict


class PipelineState(TypedDict, total=False):
    question: str            # the user's question
    rag_question: str        # short text embedded for RAG retrieval (no chat answers)
    use_rag: bool            # DEV ONLY: False skips RAG for this run (sidebar toggle); default True
    queries: list[str]       # PubMed queries the Searcher ran
    search_log: list[dict]   # [{"query": ..., "pmids": [...]}]
    abstracts: dict          # {pmid: {"pmid", "title", "abstract", ...}}
    rag_candidates: list     # exact sentence candidates returned by pgvector RAG
    rag_abstracts: dict      # PMID records containing only selected RAG sentences
    rag_succeeded: bool      # true when retrieval completed, including zero matches
    rag_error: str           # set when RAG_REQUIRED=false and full abstracts were used instead
    extraction: dict         # raw Extractor output: claims, evidence_sufficient, gap_note
    verified: list[dict]     # claims that passed the Verifier
    rejected: list[dict]     # claims the Verifier dropped, with the reason
    answer: str              # final text shown to the user
    notes: list[str]         # short log lines for debugging
