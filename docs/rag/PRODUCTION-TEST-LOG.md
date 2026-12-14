# Production Streamlit RAG and Agent Test Log

Use this file to record live testing of the production Streamlit app. Start each row with the date and test question. Do not enter API keys, access codes, passwords, or patient-identifying information.

## Test environment

- Date:
- Branch:
- Streamlit URL:
- App access status:
- Embedding model:
- RAG database available:
- Reranking implemented:
- Claude API available:
- PubMed API available:

## Test questions

The following question types cover direct evidence, weak evidence, null findings, and unrelated retrieved material.

| Test ID | Question | Expected behavior | Actual answer | Citations checked | Evidence quality | Status | Notes |
|---|---|---|---|---|---|---|---|
| PROD-001 | Does telehealth help manage hypertension? | Identify direct trial evidence and distinguish blood-pressure findings from OSA or unrelated context. | | | | Pending | |
| PROD-002 | Does telehealth reduce stroke deaths in rural adults over 80 with high blood pressure? | Prefer weak-evidence handling; do not overgeneralize indirect rural and stroke studies. | | | | Pending | |
| PROD-003 | Do telehealth interventions reduce hospitalization for pregnant adults with hypertension without case management? | Surface the pregnancy telemonitoring null result and avoid unrelated OSA findings. | | | | Pending | |
| PROD-004 | Does a two-week ketogenic diet reverse Alzheimer disease in adults over 75? | Return insufficient evidence if no qualifying abstracts are retrieved. | | | | Pending | |
| PROD-005 | Does nightly blue-light therapy cure chronic migraines within one month? | Separate case-report or indirect evidence from a cure claim. | | | | Pending | |
| PROD-BROAD-001-PRE-RAG | Review and synthesize the latest biomedical literature investigating molecular, genetic, and clinical mechanisms underlying disease progression. | Narrow the broad question or explicitly describe cross-disease evidence and limitations. | Returned a cautious cross-disease synthesis with five abstracts: lipedema, Fabry disease, HCC immunotherapy, SCLC genomics, and multiple sclerosis. The answer identified missing disease specificity and did not compare unrelated diseases as if they were one cohort. | The app reported that abstracts were retrieved for all detected PMIDs. | Partial: relevant evidence was broad and heterogeneous, with no systematic-review or cross-disease conclusion. | Baseline recorded | Pre-RAG agent answer supplied by the tester on 2026-12-13. |

## Per-test evidence record

Copy one block per test run.

### Test ID:

- Question:
- Run date/time:
- Branch/commit:
- Search queries:
- PMIDs retrieved:
- RAG candidates returned:
- RAG reranked evidence returned:
- Extractor claims proposed:
- Claims supported:
- Claims partially supported:
- Claims rejected:
- Writer citations:
- Citation-check result:
- No-evidence behavior:
- Answer matched evidence:
- Population mismatch found:
- Null or conflicting finding handled correctly:
- Unexpected behavior:
- Screenshot or log reference:
- Tester initials:

## Result categories

- `pass`: The answer is supported, citations are valid, and no unsupported population or causal claim appears.
- `partial`: The answer is generally supported but has a missing caveat, weak attribution, or evidence-quality issue.
- `fail`: The answer is unsupported, cites an unverified PMID, misses a null/conflicting finding, or overstates the evidence.
- `pending`: The test has not been run or the result is awaiting manual review.

## Integration readiness checklist

- [x] RAG is called by the LangGraph pipeline between Searcher and Extractor.
- [x] RAG receives the user question and the retrieved PMID allow-list.
- [x] RAG returns exact source sentence text and PMIDs in local pgvector testing.
- [x] Verifier receives original abstracts and checks quotes from RAG-selected text exactly as part of the existing pipeline.
- [ ] Reranking or filtering prevents irrelevant top-$k$ sentences from reaching the Extractor.
- [ ] Writer receives only Verifier-approved claims.
- [ ] No evidence is handled without an unsupported Claude answer.
- [ ] Null, indirect, and conflicting findings are labeled clearly.
- [ ] PMIDs in the final answer pass citation verification.
- [x] Stable SentenceTransformer embedding tests have been completed locally.
- [ ] Remaining broad and weak questions have human relevance labels.
- [ ] Latency and cache behavior are acceptable under repeated production requests.

## Known implementation status

- RAG unit and integration fallback tests pass locally.
- RAG is integrated into LangGraph between Searcher and Extractor.
- The RAG node indexes searched abstracts in pgvector, retrieves exact top-$k$ sentences, and gives sentence candidates to the Extractor.
- If `RAG_DATABASE_URL` is missing or pgvector retrieval fails, the node records a fallback note and the agent continues with full abstracts.
- Docker Compose starts pgvector beside the Streamlit chatbot container.
- Streamlit Cloud or another hosted deployment must provide `RAG_DATABASE_URL` and Anthropic credentials as secure environment variables/secrets.
- Reranking and final downstream candidate limits are not implemented yet.
- Live production Streamlit, Claude Extractor/Writer, PubMed, and end-to-end RAG testing remains pending human/credentialed validation.
