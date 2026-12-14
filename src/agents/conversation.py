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


def retrieval_question(question: str, history: list) -> str:
    """Short text to embed for RAG: the current question, then earlier user questions.

    Assistant answers are left out because they are long, and the embedding model
    truncates its input. The current question goes first so it is never cut off;
    earlier questions (newest first) keep follow-ups like "What about pregnancy?" on topic.
    """
    earlier = [
        message.content.strip()
        for message in reversed(history)
        if getattr(message, "type", None) == "human"
        and isinstance(message.content, str)
        and message.content.strip()
    ]
    return "\n".join([question, *earlier])