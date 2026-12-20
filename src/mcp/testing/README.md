# MCP Server Test Results

December 5, 2026. I connected the MCP server to Claude Code and asked it three research questions using only the `pubmed` tools. I then checked every citation (16 in total) against PubMed.

## Setup

```bash
claude mcp add pubmed -- /opt/anaconda3/bin/python "$(pwd)/src/mcp_server/server.py"  # path at the time; now src/mcp/server/server.py
```

`/mcp` showed `pubmed · connected · 2 tools`.

## Automated tests

| Test | Result |
|---|---|
| `python src/mcp_server/test_client.py` (now `src/mcp/server/test_client.py`) | All checks passed |
| `python src/agent.py` (agent still works, unchanged) | Ran, citation check `passed: True` |

## Question 1: normal question

> Using only the pubmed tools, what does research say about telehealth for managing high blood pressure? Cite the PMID, year and journal for each finding.

- 6 tool calls (1 search, 5 abstracts), 24 seconds, no errors.

| PMID | Year and journal correct? | Numbers in the abstract? |
|---|---|---|
| 36357066 | Yes, 2022, Primary Care | No numbers cited |
| 30546052 | Yes, 2019, J Hum Hypertens | Yes (pharmacist finding) |
| 37614638 | Yes, 2023, Int J Public Health | Yes ("86%") |
| 38248553 | Yes, 2024, Int J Environ Res Public Health | Yes ("42 studies, 2013–2023") |
| 38457122 | Yes, 2024, Telemed J E Health | Yes ("46,520", "83% → 79%") |

**Good:** every PMID was retrieved, year and journal were correct, and every number was in its abstract.
**Weaker:** only 1 search (5 papers, no trials). The overall takeaway was stronger than the evidence. It didn't say it read abstracts only.

## Question 2: weak evidence

> Using only the pubmed tools, does telehealth reduce stroke deaths in rural adults over 80 with high blood pressure?

- 10 tool calls (several searches), 29 seconds, no errors.
- It opened with: "No study specifically addresses rural adults over 80 with hypertension and stroke mortality via telehealth."

| PMID | Year and journal correct? | Details in the abstract? |
|---|---|---|
| 39357612 | Yes, 2024, J Stroke Cerebrovasc Dis | Yes ("21,904", "p=0.003") |
| 38870358 | Yes, 2024, J Public Health Manag Pract | Yes (rural Georgia, stroke mortality) |
| 40934495 | Yes, 2025, JMIR mHealth uHealth | Yes (50 villages, cost-effective). It's an economic evaluation of the trial, but the answer called it the trial. |
| 24309587 | Yes, 2014, Stroke | Yes (quote matches) |

**Good:** it said plainly that there is no direct evidence, marked each study's limits ("not restricted to ≥80"), and searched more for the harder question.
**Weaker:** it still didn't say it read abstracts only.

## Question 3: recency (uses the `year` field)

> Using only the pubmed tools, what are the most recent studies on SGLT2 inhibitors for heart failure? List them by year.

- 12 tool calls (several searches), no errors. It grouped the papers by year, newest first.

| PMID | Year and journal correct? | Numbers in the abstract? |
|---|---|---|
| 40884036 | Yes, 2025, Circulation | Yes ("2401", HR 0.86, p=0.20, 0.71, 0.57) |
| 40892608 | Yes, 2025, JACC | Yes ("89 RCTs", "103,754", HR 0.39, 5.3 and 0.7 years) |
| 38806171 | Yes, 2025, ESC Heart Failure | Yes. The title says "2024 update", but PubMed lists it as 2025. |
| 38631776 | Yes, 2024, JACC | Yes |
| 38184133 | Yes, 2024, Curr Probl Cardiol | Yes |
| 39576469 | Yes, 2024, Clin Pharmacokinet | Yes ("42 publications", canagliflozin) |
| 36914068 | Yes, 2023, Indian Heart J | Yes ("six RCTs", "15,769", HR 0.79, 0.77) |

**Good:** it used the new `year` field to sort, every year matched PubMed, and every number was in its abstract.
**Weaker:** these aren't really the *most recent* studies. `search_pubmed` sorts by relevance and returns only 5 results, so the newest paper found is from 2025, even though this test ran in December 2026. "Most recent" questions need a date sort or date filter in `search_pubmed`. That change would be in `tools.py`, so it's Zaed's call.

## Takeaways

- The server works in a real MCP client. Every year and journal across all three questions was correct, and no tool calls failed.
- The new `year` field works: the client sorted by it correctly.
- "Latest" or "most recent" questions don't really work yet, because search has no date sort. Possible change to `tools.py`: add a `sort` option, or a date filter.
- Claude Code doesn't follow the agent's rules (max 3 searches, say "abstracts only", separate populations), so answer quality depends on the client. The tools themselves are reliable.
- Next: run the same questions through the agent pipeline and compare.
