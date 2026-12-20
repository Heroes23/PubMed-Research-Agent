"""Connect the Searcher, RAG retriever (required by default), Extractor, Verifier and Writer.

START -> searcher -> rag -> extractor -> verifier -> writer -> END
                 \\__ (no abstracts found) ______________/
"""

from langgraph.graph import END, START, StateGraph

from agents.extractor import extractor_node
from agents.retrieval import check_rag_configured, rag_node
from agents.searcher import searcher_node
from agents.state import PipelineState
from agents.verifier import verifier_node
from agents.writer import writer_node


def route_after_search(state: PipelineState) -> str:
    """Skip reading and verifying when the search found no abstracts."""
    return "extractor" if state.get("abstracts") else "writer"


def build_graph():
    builder = StateGraph(PipelineState)
    builder.add_node("searcher", searcher_node)
    builder.add_node("rag", rag_node)
    builder.add_node("extractor", extractor_node)
    builder.add_node("verifier", verifier_node)
    builder.add_node("writer", writer_node)

    builder.add_edge(START, "searcher")
    builder.add_conditional_edges(
        "searcher", route_after_search, {"extractor": "rag", "writer": "writer"}
    )
    builder.add_edge("rag", "extractor")
    builder.add_edge("extractor", "verifier")
    builder.add_edge("verifier", "writer")
    builder.add_edge("writer", END)
    return builder.compile()


graph = build_graph()


def run_question(
    question: str, rag_question: str | None = None, use_rag: bool = True
) -> PipelineState:
    """Run the pipeline. use_rag=False is for DEV comparisons only (sidebar toggle)."""
    if use_rag:
        # A missing database URL is known up front, so fail before spending Claude and PubMed calls
        check_rag_configured()
    exact_question = rag_question or question
    return graph.invoke(
        {"question": question, "rag_question": exact_question, "use_rag": use_rag}
    )
