import os
import secrets
import threading
from datetime import date

import streamlit as st

# On a host, copy Streamlit secrets into environment variables before importing the agent
try:
    for key, value in st.secrets.items():
        os.environ.setdefault(key, str(value))
except FileNotFoundError:
    pass  # running locally with .env

from langchain_core.messages import HumanMessage

from agent import graph  # also loads .env
from citations import check_citations

ACCESS_CODE = os.getenv("APP_ACCESS_CODE")
DAILY_LIMIT = int(os.getenv("DAILY_LIMIT", "20"))
MAX_TURNS = 5  # questions per chat, so the history doesn't keep growing


@st.cache_resource
def shared_usage() -> dict:
    """One lock and daily counter shared by every visitor."""
    return {"lock": threading.Lock(), "day": date.today(), "count": 0}


def run_agent(question: str, history: list) -> tuple[str, list]:
    """Run the agent with earlier messages so follow-up questions work."""
    state = graph.invoke(
        {"messages": history + [HumanMessage(content=question)], "search_count": 0},
        {"recursion_limit": 50},
    )
    return str(state["messages"][-1].text), state["messages"]


def reset_chat() -> None:
    st.session_state.chat = []     # what the user sees
    st.session_state.history = []  # what the agent remembers


st.set_page_config(page_title="PubMed Research Agent")
st.title("PubMed Research Agent")
st.caption(
    "Independent project, not affiliated with PubMed, NLM or NIH. Research information "
    "only, not medical advice. Uses abstracts only and can make mistakes. "
    "**Do not enter patient or personal information.** Questions are sent to Anthropic, "
    "and search queries are sent to NCBI. "
    "[NCBI disclaimer and copyright notice](https://www.ncbi.nlm.nih.gov/home/about/policies)"
)

# Access code screen
if not st.session_state.get("allowed"):
    code = st.text_input("Access code", type="password")
    if code:
        if ACCESS_CODE and secrets.compare_digest(code.encode(), ACCESS_CODE.encode()):
            st.session_state.allowed = True
            st.rerun()
        st.error("Invalid access code.")
    st.stop() 

if "chat" not in st.session_state:
    reset_chat()

st.sidebar.button("New chat", on_click=reset_chat)

for message in st.session_state.chat:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

turns = sum(m["role"] == "user" for m in st.session_state.chat)
if turns >= MAX_TURNS:
    st.info("This chat reached its limit. Click **New chat** in the sidebar.")
    st.stop()

question = st.chat_input("Ask a research question", max_chars=500)

if question:
    usage = shared_usage()

    if not usage["lock"].acquire(blocking=False):
        st.warning("The agent is busy. Please try again shortly.")
        st.stop()

    try:
        if usage["day"] != date.today():
            usage.update(day=date.today(), count=0)
        if usage["count"] >= DAILY_LIMIT:
            st.warning("The daily limit has been reached.")
            st.stop()
        usage["count"] += 1

        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            try:
                with st.spinner("Searching PubMed and reading abstracts..."):
                    answer, history = run_agent(question, st.session_state.history)
            except Exception as error:
                print(f"Agent run failed: {error!r}")
                st.error("Something went wrong. Please try again.")
                key = os.getenv("ANTHROPIC_API_KEY", "")
                chain, e = [], error
                while e is not None and len(chain) < 6:
                    chain.append(type(e).__name__)
                    e = e.__cause__ or e.__context__
                st.code(
                    f"errors: {' <- '.join(chain)}\n"
                    f"key set: {bool(key)}\n"
                    f"key has spaces or line breaks: {any(c.isspace() for c in key)}\n"
                    f"key starts with sk-ant-: {key.startswith('sk-ant-')}\n"
                    f"key is plain ASCII: {key.isascii()}\n"
                    f"custom API URL set: {bool(os.getenv('ANTHROPIC_BASE_URL') or os.getenv('ANTHROPIC_API_URL'))}"
                )
                import re
                root = error
                for _ in range(10):
                    root = root.__cause__ or root.__context__ or root
                message = str(root)
                if key:
                    message = message.replace(key, "[hidden]")
                message = re.sub(r"""b(['"]).*\1""", "[hidden]", message, flags=re.S)
                message = re.sub(r"sk-ant-\S+", "[hidden]", message)
                names = sorted(n for n in os.environ if n.startswith("ANTHROPIC_"))
                st.code(
                    f"root message: {message}\n"
                    f"key is printable: {key.isprintable()}\n"
                    f"Anthropic setting names: {names}"
                )
                st.stop()

            report = check_citations(answer, history)
            if not report["cited"]:
                answer += "\n\n*Citation check: no PMIDs cited.*"
            elif report["passed"]:
                answer += "\n\n*Citation check: abstracts were retrieved for all detected PMIDs. Claims are not verified.*"
            else:
                answer += "\n\n*Citation check failed. Abstracts not retrieved for: " + ", ".join(report["not_retrieved"]) + "*"
            st.markdown(answer)
    finally:
        usage["lock"].release()

    st.session_state.history = history
    st.session_state.chat += [
        {"role": "user", "content": question},
        {"role": "assistant", "content": answer},
    ]
    st.rerun()