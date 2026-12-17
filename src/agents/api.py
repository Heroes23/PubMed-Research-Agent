import json
import logging
import os
import secrets
import sys
import threading
import time
import traceback
from datetime import date
from pathlib import Path

import streamlit as st

# On a host, copy Streamlit secrets into environment variables before importing the agent
try:
    for key, value in st.secrets.items():
        os.environ.setdefault(key, str(value))
except FileNotFoundError:
    pass  # running locally with .env

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

# Put src/ on the import path so `agents` can be found when this file is run directly
SRC_DIR = str(Path(__file__).resolve().parents[1])
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

# Streamlit Cloud updates the files when a PR is merged, but the running process keeps
# modules it already imported. This script is re-read on every run, the rest of our code
# is not, so without this a merge that changes src/agents/ or src/rag/ leaves old code
# running (or crashes with ImportError) until someone with admin access reboots the app.
_PROJECT_PACKAGES = ("agents", "rag")
# Each module we import is stamped with its file's timestamp at import time. The stamp
# lives on the module object itself, so it cannot go stale or be reset by Streamlit's cache.
_STAMP = "_pubmed_agent_loaded_mtime"


@st.cache_resource(show_spinner=False)
def _reload_lock() -> threading.Lock:
    """One lock for all sessions, so two page loads never reload modules at the same time."""
    return threading.Lock()


def _project_modules() -> dict:
    prefixes = tuple(package + "." for package in _PROJECT_PACKAGES)
    return {
        name: module
        for name, module in list(sys.modules.items())
        if name in _PROJECT_PACKAGES or name.startswith(prefixes)
    }


def _file_mtime(module) -> float | None:
    try:
        return os.path.getmtime(module.__file__)
    except (AttributeError, TypeError, OSError):
        return None


def _is_stale(module) -> bool:
    """Unstamped (loaded before this check existed) or its file changed since import."""
    if _file_mtime(module) is None:
        return False  # nothing on disk to compare with
    return getattr(module, _STAMP, None) != _file_mtime(module)


def _forget_project_modules() -> None:
    """Drop our modules so the next import reads the current files from disk."""
    for name in _project_modules():
        del sys.modules[name]


def _import_app_modules():
    from agents.citations import check_citations
    from agents.conversation import question_with_history, retrieval_question
    from agents.graph import run_question  # RAG-integrated LangGraph pipeline
    from agents.retrieval import RagUnavailableError, rag_caption, rag_notice

    return (
        check_citations, question_with_history, retrieval_question, run_question,
        RagUnavailableError, rag_caption, rag_notice,
    )


with _reload_lock():
    # 1. Any of our modules is out of date with its file (a merge was deployed): start fresh
    if any(_is_stale(module) for module in _project_modules().values()):
        print("Project files changed since they were imported; reloading src/agents and src/rag")
        _forget_project_modules()
    try:
        _app_modules = _import_app_modules()
    except ImportError:
        # 2. Backstop, e.g. a file edited twice within the clock's resolution: start fresh, retry once
        print("Stale modules caused an ImportError; reloading src/agents and src/rag")
        _forget_project_modules()
        _app_modules = _import_app_modules()
    # Stamp newly imported modules. Modules Streamlit's own file watcher re-imported during
    # local development are new objects without a stamp, so they are stamped here too.
    for _module in _project_modules().values():
        if not hasattr(_module, _STAMP):
            setattr(_module, _STAMP, _file_mtime(_module))

(
    check_citations, question_with_history, retrieval_question, run_question,
    RagUnavailableError, rag_caption, rag_notice,
) = _app_modules

# Send pipeline warnings (e.g. RAG fallback) to stderr, which is the Streamlit Cloud app log.
# Streamlit reruns this script on every interaction, so add the handler only once.
_agents_logger = logging.getLogger("agents")
if not _agents_logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    _agents_logger.addHandler(_handler)
    _agents_logger.setLevel(logging.INFO)
    _agents_logger.propagate = False

ACCESS_CODE = os.getenv("APP_ACCESS_CODE")
DAILY_LIMIT = int(os.getenv("DAILY_LIMIT", "20"))
MAX_TURNS = 5  # questions per chat, so the history doesn't keep growing


@st.cache_resource
def shared_usage() -> dict:
    """One lock and daily counter shared by every visitor."""
    return {"lock": threading.Lock(), "day": date.today(), "count": 0}


def run_agent(question: str, history: list, use_rag: bool = True) -> tuple[str, list, str, str]:
    """Run the RAG-integrated agent; return the answer, a citation-checkable history,
    a notice to show if RAG_REQUIRED=false and RAG fell back, and an evidence caption.
    The notice and caption are display-only and kept out of the history.
    use_rag=False comes from the DEV-only sidebar toggle."""
    state = run_question(
        question_with_history(question, history),
        rag_question=retrieval_question(question, history),
        use_rag=use_rag,
    )
    answer = str(state.get("answer", "No answer was produced."))

    citation_history = list(history)
    citation_history.append(HumanMessage(content=question))

    retrieved = state.get("rag_abstracts") or state.get("abstracts", {})
    for pmid, record in retrieved.items():
        citation_history.append(
            ToolMessage(
                content=json.dumps({**record, "pmid": str(pmid)}),
                tool_call_id=f"rag-{pmid}",
                status="success",
            )
        )

    citation_history.append(AIMessage(content=answer))
    return answer, citation_history, rag_notice(state), rag_caption(state)


def reset_chat() -> None:
    st.session_state.chat = []     # what the user sees
    st.session_state.history = []  # what the agent remembers


st.set_page_config(page_title="PubMed Research Agent", page_icon="🔬")

EXAMPLES = [
    "Does telehealth help manage high blood pressure?",
    "Can walking improve blood sugar in adults with type 2 diabetes?",
    "Does mindfulness reduce burnout in nurses?",
]


def pick_example(text: str) -> None:
    st.session_state.pending = text


st.title("🔬 PubMed Research Agent")
st.markdown("Ask a research question and get a summary with **PubMed citations**.")
st.caption(
    "Research information only, not medical advice. Uses abstracts only and can make "
    "mistakes. **Do not enter patient or personal information.** Independent project, "
    "not affiliated with PubMed, NLM or NIH. Questions are sent to Anthropic, and "
    "search queries are sent to NCBI. "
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

with st.sidebar:
    st.button("➕ New chat", on_click=reset_chat, width="stretch")
    st.divider()
    st.subheader("How it works")
    st.markdown(
        "1. Searches PubMed (up to 3 searches per question)\n"
        "2. Reads article abstracts\n"
        "3. Writes a summary with PMIDs\n"
        "4. Checks that cited abstracts were retrieved"
    )
    st.caption("Check important claims against the original articles.")

    # DEV ONLY: lets the team compare answers with and without RAG on the live app,
    # without changing Streamlit secrets or redeploying. It is per browser session,
    # on by default, and turning it off skips the RAG database for this session only.
    # Remove it (and run_question's use_rag argument) once the RAG comparison is done.
    st.divider()
    st.toggle(
        "Use RAG (dev)",
        value=True,
        key="use_rag",
        help="Developer setting for testing. Off: answers are written from the full abstracts "
        "instead of the most relevant sentences. Leave it on for normal use.",
    )

# Show example questions on an empty chat
if not st.session_state.chat and "pending" not in st.session_state:
    st.markdown("#### Try an example")
    for example in EXAMPLES:
        st.button(example, on_click=pick_example, args=(example,), width="stretch")

AVATARS = {"user": "🧑", "assistant": "🔬"}

for message in st.session_state.chat:
    with st.chat_message(message["role"], avatar=AVATARS[message["role"]]):
        st.markdown(message["content"])
        if message.get("caption"):
            st.caption(message["caption"])

turns = sum(m["role"] == "user" for m in st.session_state.chat)
if turns >= MAX_TURNS:
    st.info("This chat reached its limit. Click **New chat** in the sidebar.")
    st.stop()

typed = st.chat_input("Ask a research question", max_chars=500)
question = typed or st.session_state.pop("pending", None)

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

        with st.chat_message("user", avatar=AVATARS["user"]):
            st.markdown(question)

        with st.chat_message("assistant", avatar=AVATARS["assistant"]):
            try:
                started = time.perf_counter()
                with st.spinner("Searching PubMed and reading abstracts..."):
                    answer, history, notice, caption = run_agent(
                        question,
                        st.session_state.history,
                        use_rag=st.session_state.get("use_rag", True),  # DEV toggle
                    )
                elapsed = time.perf_counter() - started
            except RagUnavailableError:
                # Full traceback, including the database or embedding cause, goes to the app logs
                traceback.print_exc()
                st.error(
                    "The evidence database is unavailable right now, so no answer was produced. "
                    "Please try again later."
                )
                st.stop()
            except Exception:
                traceback.print_exc()
                st.error("Something went wrong. Please try again.")
                st.stop()

            report = check_citations(answer, history)
            if not report["cited"]:
                answer += "\n\n*Citation check: no PMIDs cited.*"
            elif report["passed"]:
                answer += "\n\n*Citation check: abstracts were retrieved for all detected PMIDs. Claims are not verified.*"
            else:
                answer += "\n\n*Citation check failed. Abstracts not retrieved for: " + ", ".join(report["not_retrieved"]) + "*"
            if notice:
                answer += "\n\n" + notice
            caption = " · ".join(part for part in (caption, f"Answered in {elapsed:.0f} s") if part)
            st.markdown(answer)
            st.caption(caption)
    finally:
        usage["lock"].release()

    st.session_state.history = history
    st.session_state.chat += [
        {"role": "user", "content": question},
        {"role": "assistant", "content": answer, "caption": caption},
    ]
    st.rerun()