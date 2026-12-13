"""Agent 4: Writer.

Writes the final answer using ONLY claims that passed the Verifier.
If there is nothing verified, it does not call Claude at all: it says plainly
that the retrieved abstracts do not answer the question.
"""

import re

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from agents.config import WRITER_MODEL
from agents.state import PipelineState

SYSTEM_PROMPT = """You write a short, careful answer for a biomedical researcher.

You are given verified claims. Each has a PMID, a verbatim quote, a label (supported or partially_supported) and optional flags.

Rules:
1. Use ONLY the claims provided. Add nothing from your own knowledge.
2. Start with a 2 to 3 sentence short answer, then a bulleted list of findings.
3. Each finding states the claim, the PMID, and the verbatim quote in quotation marks.
4. For partially_supported claims, add a short caution that repeats the flag.
5. If claims come from different populations, keep them separate.
6. If claims disagree, say so. If there is only one source, say that.
7. Never give diagnosis or treatment advice. Never write 'causes' or 'proves' unless the quote does.
"""

FOOTER = (
    "\n\n---\n"
    "Based on PubMed abstracts only, not full papers and not a systematic review. "
    "Not medical advice. Check each quote in the linked abstract before relying on it."
)

PMID_PATTERN = re.compile(r"PMIDs?:?\s*(\d+(?:\s*[,;]\s*\d+)*)", re.IGNORECASE)

llm = ChatAnthropic(model=WRITER_MODEL, max_tokens=1500)


def format_claims(verified: list[dict]) -> str:
    lines = []
    for i, c in enumerate(verified, 1):
        flags = "; ".join(c.get("flags", [])) or "none"
        lines.append(
            f"{i}. PMID {c['pmid']} | label: {c['label']} | flags: {flags}\n"
            f"   claim: {c['claim']}\n"
            f"   quote: \"{c['quote']}\""
        )
    return "\n".join(lines)


def cited_pmids(text: str) -> set[str]:
    found: set[str] = set()
    for match in PMID_PATTERN.findall(text):
        found.update(re.findall(r"\d+", match))
    return found


def no_evidence_answer(state: PipelineState) -> str:
    """Honest 'cannot answer' message built without calling any LLM."""
    queries = state.get("queries", [])
    n_abstracts = len(state.get("abstracts", {}))
    gap = state.get("extraction", {}).get("gap_note", "")
    n_rejected = len(state.get("rejected", []))

    parts = ["The abstracts I retrieved do not contain enough verifiable evidence to answer this question."]
    if gap:
        parts.append(f"What is missing: {gap}")
    if n_rejected:
        parts.append(
            f"{n_rejected} proposed claim(s) were dropped because their quotes could not be verified in the abstracts."
        )
    parts.append(f"Searches run: {'; '.join(queries) if queries else 'none'}. Abstracts with text: {n_abstracts}.")
    parts.append("Try a more specific question, or check the full papers directly.")
    return "\n\n".join(parts)


def writer_node(state: PipelineState) -> dict:
    verified = state.get("verified", [])
    notes = list(state.get("notes", []))

    if not verified:
        notes.append("writer: no verified claims, returned 'cannot answer' without calling the LLM")
        return {"answer": no_evidence_answer(state) + FOOTER, "notes": notes}

    user_message = f"Question: {state['question']}\n\nVerified claims:\n{format_claims(verified)}"
    response = llm.invoke(
        [SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=user_message)]
    )
    answer = response.content if isinstance(response.content, str) else "".join(
        block.get("text", "") for block in response.content if isinstance(block, dict)
    )

    # Safety net: the answer may only cite PMIDs that passed verification
    allowed = {c["pmid"] for c in verified}
    extra = cited_pmids(answer) - allowed
    if extra:
        answer += f"\n\nWarning: this answer cites PMID(s) that were not verified: {', '.join(sorted(extra))}."
        notes.append(f"writer: cited unverified PMIDs {sorted(extra)}")

    n_rejected = len(state.get("rejected", []))
    if n_rejected:
        answer += f"\n\n{n_rejected} other proposed claim(s) were dropped because their quotes could not be verified."

    notes.append("writer: answer written from verified claims")
    return {"answer": answer + FOOTER, "notes": notes}
