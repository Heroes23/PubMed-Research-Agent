"""Shared settings, paths and helpers for every agent in the pipeline."""

from pathlib import Path

from dotenv import load_dotenv

AGENT_DIR = Path(__file__).resolve().parent  # holds the code, .env and requirements.txt
# Repo root = the folder that contains src/, data/, docs/
ROOT = Path(__file__).resolve().parents[2]
RUNS_DIR = ROOT / "data" / "runs"

load_dotenv(AGENT_DIR / ".env")

# Models: cheap model for search planning, stronger model for reading and writing
SEARCHER_MODEL = "claude-haiku-5-5"
EXTRACTOR_MODEL = "claude-sonnet-5-5"
WRITER_MODEL = "claude-sonnet-5-5"

# Limits enforced in Python (not just in prompts)
MAX_SEARCHES = 3
MAX_ABSTRACTS = 8
REQUEST_DELAY = 0.4  # seconds between NCBI requests (NCBI asks for <= 3/second)
EXTRACTOR_MAX_TOKENS = 6000  # room for the claims list so the JSON is never cut off
EXTRACTOR_MAX_CLAIMS = 8


def call_tool(tool_obj, **kwargs):
    """Call a function from src/agents/tools.py whether or not it is wrapped in @tool."""
    if hasattr(tool_obj, "invoke"):
        return tool_obj.invoke(kwargs)
    return tool_obj(**kwargs)