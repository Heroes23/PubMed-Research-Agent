"""Run the pipeline from the terminal and save the full run.

Usage (from the repo root):
    python src/agents/run.py "Does telehealth help manage hypertension?"

Every run is saved to data/runs/ so you can build a test set and compare changes.
"""

import json
import sys
from datetime import datetime
from pathlib import Path

# Put src/ on the import path so `agents` can be found
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents.config import RUNS_DIR
from agents.graph import run_question

DEFAULT_QUESTION = "Does telehealth help manage hypertension?"


def save_run(state: dict) -> str:
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    path = RUNS_DIR / f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    return str(path)


def main() -> None:
    question = " ".join(sys.argv[1:]).strip() or DEFAULT_QUESTION
    print(f"Question: {question}\n")

    state = run_question(question)

    print("\n".join(state.get("notes", [])))
    print("\n=== ANSWER ===\n")
    print(state["answer"])
    print(f"\nRun saved to: {save_run(state)}")


if __name__ == "__main__":
    main()
