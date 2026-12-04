"""Agent 2: Extractor.

Claude (Sonnet) reads the retrieved abstracts and returns claims in
quote -> reason -> claim order. The quote comes first, so the claim is
written from evidence instead of having a citation attached afterwards.
It is allowed to return nothing when the abstracts do not answer the question.
"""

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from config import EXTRACTOR_MODEL
from state import PipelineState

SYSTEM_PROMPT = """You extract evidence from PubMed abstracts to answer a research question.

For each finding that helps answer the question, return:
- quote: an exact, word-for-word copy of one or more consecutive sentences from ONE abstract. No edits, no ellipses, no paraphrase.
- reason: one short sentence on why the quote answers the question.
- claim: one sentence stating what the quote supports. Do not go beyond the quote: keep the same numbers and the same population, and never turn an association into a cause.
- pmid: the PMID of the abstract the quote came from.

Rules:
1. Use only the abstracts provided. Never fill gaps with background knowledge.
2. Only include findings that directly answer the question. Skip off-topic abstracts.
3. Name the population in each claim. A finding about a different group (for example pregnancy) is its own claim.
4. If the abstracts do not answer the question, return no claims, set evidence_sufficient to false, and explain what is missing in gap_note.
"""


class ExtractedClaim(BaseModel):
    quote: str = Field(description="Verbatim text copied from the abstract")
    reason: str = Field(description="Why this quote answers the question")
    claim: str = Field(description="What the quote supports, no more")
    pmid: str = Field(description="PMID of the source abstract")


class Extraction(BaseModel):
    claims: list[ExtractedClaim] = Field(default_factory=list)
    evidence_sufficient: bool = Field(
        description="False if the abstracts do not answer the question"
    )
    gap_note: str = Field(default="", description="What is missing, if anything")


llm = ChatAnthropic(model=EXTRACTOR_MODEL, max_tokens=2048)
# Sonnet 5.5 does not accept forced tool calling, so use JSON-schema output
extractor_llm = llm.with_structured_output(Extraction, method="json_schema")


def format_abstracts(abstracts: dict) -> str:
    blocks = []
    for pmid, rec in abstracts.items():
        blocks.append(
            f"PMID: {pmid}\nTitle: {rec.get('title', '')}\nAbstract: {rec.get('abstract', '')}"
        )
    return "\n\n---\n\n".join(blocks)


def extractor_node(state: PipelineState) -> dict:
    abstracts = state.get("abstracts", {})
    user_message = (
        f"Question: {state['question']}\n\nAbstracts:\n\n{format_abstracts(abstracts)}"
    )
    result = extractor_llm.invoke(
        [SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=user_message)]
    )

    if result is None:  # structured output failed to parse
        extraction = {
            "claims": [],
            "evidence_sufficient": False,
            "gap_note": "The extractor returned no usable output.",
        }
    else:
        extraction = result.model_dump()

    notes = list(state.get("notes", []))
    notes.append(f"extractor: {len(extraction['claims'])} claims proposed")
    return {"extraction": extraction, "notes": notes}
