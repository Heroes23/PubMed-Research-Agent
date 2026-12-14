"""Helpers for carrying chat context into single-question pipeline runs."""


def question_with_history(question: str, history: list) -> str:
    """Include prior user and assistant turns while excluding tool payloads."""
    turns = []
    for message in history:
        role = getattr(message, "type", None)
        content = getattr(message, "content", "")
        if role == "human":
            speaker = "User"
        elif role == "ai":
            speaker = "Assistant"
        else:
            continue

        if isinstance(content, str) and content.strip():
            turns.append(f"{speaker}: {content.strip()}")

    if not turns:
        return question

    return (
        "Previous conversation (use only to resolve references in the current question):\n"
        + "\n".join(turns)
        + f"\n\nCurrent question:\n{question}"
    )