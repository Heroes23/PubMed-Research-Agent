"""Agent 2: Extractor.

Claude (Sonnet) reads the retrieved abstracts and returns claims in
quote -> reason -> claim order. The quote comes first, so the claim is
written from evidence instead of having a citation attached afterwards.
It is allowed to return nothing when the abstracts do not answer the question.
"""

from langchain_anthropic import ChatAnthropic
from langchain_core.exceptions import OutputParserException
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from agents.config import EXTRACTOR_MAX_CLAIMS, EXTRACTOR_MAX_TOKENS, EXTRACTOR_MODEL
from agents.retrieval import abstracts_for_extraction
from agents.state import PipelineState

SYSTEM_PROMPT = f"""You extract evidence from PubMed abstracts to answer a research question.

For each finding that helps answer the question, return:
- quote: an exact, word-for-word copy of ONE or TWO consecutive sentences from ONE abstract. No edits, no ellipses, no paraphrase.
- reason: one short sentence on why the quote answers the question.
- claim: one sentence stating what the quote supports. Do not go beyond the quote: keep the same numbers and the same population, and never turn an association into a cause.
- pmid: the PMID of the abstract the quote came from.

Rules:
1. Use only the abstracts provided. Never fill gaps with background knowledge.
2. Return at most {EXTRACTOR_MAX_CLAIMS} claims. Pick the ones that most directly answer the question and cover different abstracts where possible.
3. Only include findings that directly answer the question. Skip off-topic abstracts.
4. Name the population or disease in each claim. A finding about a different group is its own claim.
5. If the abstracts do not answer the question, return no claims, set evidence_sufficient to false, and explain what is missing in gap_note.
6. If the question is very broad or vague, say so in gap_note and extract only the strongest, most direct findings.
"""


class ExtractedClaim(BaseModel):
    quote: str = Field(description="Verbatim text copied from the abstract")
    reason: str = Field(description="Why this quote answers the question")
    claim: str = Field(description="What the quote supports, no more")
    pmid: str = Field(description="PMID of the source abstract")


class Extraction(BaseModel):
    # Small fields first, so they are written before the long claims list
    evidence_sufficient: bool = Field(
        description="False if the abstracts do not answer the question"
    )
    gap_note: str = Field(default="", description="What is missing, if anything")
    claims: list[ExtractedClaim] = Field(default_factory=list)


llm = ChatAnthropic(model=EXTRACTOR_MODEL, max_tokens=EXTRACTOR_MAX_TOKENS)
# Sonnet 5.5 does not accept forced tool calling, so use JSON-schema output
extractor_llm = llm.with_structured_output(Extraction, method="json_schema")


def format_abstracts(abstracts: dict) -> str:
    blocks = []
    for pmid, rec in abstracts.items():
        blocks.append(
            f"PMID: {pmid}\nTitle: {rec.get('title', '')}\nAbstract: {rec.get('abstract', '')}"
        )
    return "\n\n---\n\n".join(blocks)


def run_extraction(messages):
    """Call Claude. Retry once with a smaller limit if the output is cut off or invalid."""
    try:
        return extractor_llm.invoke(messages), ""
    except OutputParserException:
        retry = messages + [
            HumanMessage(
                content="Your previous answer was cut off or invalid. Return at most 4 claims, "
                "keep quotes to one sentence, and finish the JSON."
            )
        ]
        try:
            return extractor_llm.invoke(retry), "extractor: first attempt failed, retry worked"
        except OutputParserException:
            return None, "extractor: output invalid twice"


def extractor_node(state: PipelineState) -> dict:
    abstracts = abstracts_for_extraction(state)
    user_message = (
        f"Question: {state['question']}\n\nAbstracts:\n\n{format_abstracts(abstracts)}"
    )
    result, note = run_extraction(
        [SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=user_message)]
    )

    if result is None:
        extraction = {
            "claims": [],
            "evidence_sufficient": False,
            "gap_note": "The extractor could not return valid output. "
            "Try a narrower, more specific question.",
        }
    else:
        extraction = result.model_dump()

    notes = list(state.get("notes", []))
    if note:
        notes.append(note)
    notes.append(f"extractor: {len(extraction['claims'])} claims proposed")
    return {"extraction": extraction, "notes": notes}
