# Comparison

The same questions asked in the live app with and without RAG (December 17), using the "Use RAG (dev)" toggle. Full answers and notes: [`PRODUCTION-TEST-LOG.md`](PRODUCTION-TEST-LOG.md).

**Result: RAG did not clearly help.**
- Quotes were equally accurate; neither version had factual errors.
- RAG answers were less complete: three times they missed the key evidence.
- RAG was about 4 s slower (32 s vs 28 s).
- An AI reviewer rated the answer without RAG better on 5 of 6 questions.

To repeat it, ask the same six questions (from [`TEST-QUESTIONS.json`](../evaluation/TEST-QUESTIONS.json)) in the order and chats listed in the log, with the toggle on, then off, and add the runs to the log.
