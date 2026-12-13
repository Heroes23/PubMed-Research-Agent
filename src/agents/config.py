"""Shared settings, paths and helpers for every agent in the pipeline."""

import sys
from pathlib import Path

from dotenv import load_dotenv

# Repo root = the folder that contains scripts/, src/, data/, docs/
ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "src"
RUNS_DIR = ROOT / "data" / "runs"

# Lets the agents do `from tools import search_pubmed, get_abstract`
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

load_dotenv(ROOT / ".env")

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
    """Call a function from src/tools.py whether or not it is wrapped in @tool."""
    if hasattr(tool_obj, "invoke"):
        return tool_obj.invoke(kwargs)
    return tool_obj(**kwargs)