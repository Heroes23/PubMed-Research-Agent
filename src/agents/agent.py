# Importing Libraries: 
import json
import sys
import time
from pathlib import Path
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langgraph.graph import END, START, MessagesState, StateGraph

# Put src/ on the import path so `agents` can be found when this file is run directly
SRC_DIR = str(Path(__file__).resolve().parents[1])
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from agents.citations import check_citations
from agents.tools import get_abstract, search_pubmed

# Load the API key from .env in this folder
load_dotenv(Path(__file__).resolve().parent / ".env")

MAX_SEARCHES = 3

SYSTEM_PROMPT = f"""You are a PubMed research assistant.
1. Search PubMed, then read abstracts before you draw conclusions.
2. You may search up to {MAX_SEARCHES} times. Search again only if the evidence is weak.
3. Use only what the retrieved abstracts say. Cite the PMID after each finding.
4. Report findings, disagreements and unknowns. If evidence is not enough, say so.
5. State that you reviewed abstracts only. This is not a systematic review.
6. Do not give a diagnosis or treatment advice.
7. Base the short answer on studies that match the question's population. Report other groups, such as pregnancy, in a separate section.
"""

# Map each tool's name to the tool
tools = [search_pubmed, get_abstract]
tools_by_name = {t.name: t for t in tools}

# Create the model and tell it which tools exist
llm = ChatAnthropic(model="claude-haiku-5-5", max_tokens=2048)
llm_with_tools = llm.bind_tools(tools)


# State: the message history plus a search counter
class AgentState(MessagesState):
    search_count: int


def call_model(state: AgentState) -> dict:
    """Ask Claude what to do next."""
    messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]
    return {"messages": [llm_with_tools.invoke(messages)]}


def run_tools(state: AgentState) -> dict:
    """Run the tools Claude asked for and enforce the search limit."""
    search_count = state["search_count"]
    results = []

    for call in state["messages"][-1].tool_calls:
        print(f"Tool: {call['name']}  Input: {call['args']}")
        status = "success"

        if call["name"] == "search_pubmed" and search_count >= MAX_SEARCHES:
            content = "Search limit reached. Do not search again. Use the evidence you have."
            status = "error"
        else:
            if call["name"] == "search_pubmed":
                search_count += 1
            time.sleep(0.4)  # stay under 3 PubMed requests per second
            try:
                output = tools_by_name[call["name"]].invoke(call["args"])
                content = json.dumps(output)
            except Exception as error:
                content = f"Tool failed: {error}"
                status = "error"

        results.append(
            ToolMessage(content=content, tool_call_id=call["id"], status=status)
        )

    return {"messages": results, "search_count": search_count}


def should_continue(state: AgentState) -> str:
    """Go to the tools if Claude asked for one. Otherwise, stop."""
    return "tools" if state["messages"][-1].tool_calls else END


# Build the graph
builder = StateGraph(AgentState)
builder.add_node("model", call_model)
builder.add_node("tools", run_tools)
builder.add_edge(START, "model")
builder.add_conditional_edges("model", should_continue, ["tools", END])
builder.add_edge("tools", "model")
graph = builder.compile()


if __name__ == "__main__":
    question = "Does telehealth help manage high blood pressure?"
    final_state = graph.invoke(
        {"messages": [HumanMessage(content=question)], "search_count": 0},
        {"recursion_limit": 50},  # hard stop on total graph steps
    )
    print("\n=== Summary ===")
    print(final_state["messages"][-1].text)

    report = check_citations(
        final_state["messages"][-1].text, final_state["messages"]
    )
    print("\n=== Citation check ===")
    print(report)