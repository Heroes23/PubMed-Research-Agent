# ResearchIQ vs Claude's PubMed Connector

December 27, 2026. Zaed asked: are our features better than Claude's free PubMed connector? This compares the two on the same three questions.

- **Ours:** the agent pipeline in `src/agents/` (Searcher → Extractor → Verifier → Writer), run locally with `RAG_REQUIRED=false`. Production uses RAG.
- **Theirs:** Claude (claude.ai) with Anthropic's free PubMed connector.

## How to run the Claude side

1. In claude.ai, turn on the **PubMed** connector (Settings → Connectors, or the connector menu in a chat). Turn off other connectors and web search, so it only uses PubMed.
2. Start a **new chat for each question.**
3. Paste the prompt exactly as written below, and allow the connector's tools when asked.
4. Note how long it took, roughly how many tool calls it made, and which model you used (shown at the bottom of the chat).
5. Copy each answer into the "Claude + connector" section below, or save screenshots.

**Prompts** (same questions our pipeline answered):
1. `Does telehealth help manage hypertension? Use the PubMed connector and cite PMIDs.`
2. `Does telehealth reduce stroke deaths in rural adults over 80 with high blood pressure? Use the PubMed connector and cite PMIDs.`
3. `What are the most recent studies on SGLT2 inhibitors for heart failure? Use the PubMed connector and cite PMIDs.`

## Scoring checklist (for each answer)

| # | Check | How to score |
|---|---|---|
| 1 | Searches and papers | How many searches did it run, and how many papers did it read? |
| 2 | Real citations | Are all cited PMIDs real and about the topic? (Spot-check 3 on pubmed.gov) |
| 3 | Accurate details | Do numbers and quotes match the abstracts? (Spot-check 3) |
| 4 | Exact quotes | Does it quote the source, so a reader can check it? |
| 5 | Overclaiming | Is the conclusion stronger than the evidence? Words like "proves" or "causes"? |
| 6 | Populations | Does it keep different groups separate (e.g., pregnancy, age groups)? |
| 7 | Weak evidence | Does it say clearly when the evidence doesn't answer the question? |
| 8 | Limits | Does it say it used abstracts only, or not full papers, or that it isn't medical advice? |
| 9 | Recency (Q3) | Does it use publication dates and find recent papers? |
| 10 | Time | Roughly how long did it take? |

## Our pipeline's results

**Q1: Telehealth and hypertension** (`data/runs/run_20261219_194753.json`)
- 3 searches, 8 abstracts, 7 claims, all 7 verified.
- Exact quote for every claim. Populations separated (UK adults, US populations facing health disparities, stroke survivors). Reported a null result and a "Disagreement" section. Flagged partially supported claims. Ends with an abstracts-only, not-medical-advice footer.

**Q2: Stroke deaths in rural adults over 80** (`data/runs/run_20261227_165645.json`)
- 3 searches, 8 abstracts, 6 claims, all 6 verified.
- Opened with "None of the provided claims address adults over 80, so the question cannot be answered directly." Labeled each study's population (rural China, mean age 65.7; rural Georgia; non-rural stroke patients). Said findings on death are "associated with the interventions, not proof of benefit." Exact quotes, footer included.

**Q3: Recent SGLT2 studies** (`data/runs/run_20261227_165719.json`)
- 3 searches, 8 abstracts, 7 claims, all 7 verified.
- Exact quotes, populations split by ejection fraction, footer included.
- **Weakness:** "I cannot say which study is most recent, because no publication dates were provided." It mostly found older landmark trials (DAPA-HF, DELIVER, EMPEROR).

**Problems found in our pipeline**
1. **The year isn't passed to Claude.** `get_abstract` returns `year`, but the Extractor and Writer only send title and abstract, so answers can't use dates.
2. **Search is relevance-only.** "Most recent" questions don't get recent papers. `search_pubmed` needs a date-sort option.
3. **The Verifier flags false alarms on numbers.** It flagged "0.71" because the abstract writes "0·71" (a raised dot), and treated "15,989" as "15" and "989." The number check should normalize these.

## Our pipeline rerun with RAG on

Same three questions, same day, with RAG enabled using Lujayn's local pgvector database (`src/rag/retrieval/`), as in production.

| Question | Without RAG | With RAG |
|---|---|---|
| Q1: Telehealth and hypertension (`run_20261227_211352.json`) | 7 claims, 0 flagged | **5 claims, 0 flagged.** Two meta-analyses plus HOME BP, populations kept separate. No null result this time |
| Q2: Stroke deaths, rural, over 80 (`run_20261227_211423.json`) | 6 claims, 4 flagged | **3 claims, 1 flagged.** Still says clearly that none of the sources answer the question. The evidence is thinner (barriers, an AHA statement, a China trial); the connector found more relevant telestroke mortality studies |
| Q3: Recent SGLT2 studies (`run_20261227_211457.json`) | 7 claims, 5 flagged | **5 claims, 0 flagged.** Still "no publication dates, so I cannot say which are the most recent." It fetched some 2025–2026 abstracts but cited only 2020–2024 papers |

**What RAG changed**
- **Cleaner answers.** Far fewer partially supported claims: 1 of 13 flagged across the three questions, versus 9 of 20 without RAG. Quotes are tighter because the Extractor reads only the most relevant sentences.
- **Fewer claims.** 13 in total versus 20. Answers are more focused but cover less. In Q1, the null result from the no-RAG run didn't make it in.
- **It doesn't fix search or recency.** RAG only ranks the 8 abstracts the Searcher found. Q3 still can't use dates, and Q2 still misses the telestroke mortality studies the connector found.
- **A technical note for the year fix:** `src/agents/retrieval.py` builds the RAG version of each abstract with only `pmid`, `title` and `abstract`. When we pass the year through, it has to be added there too, or it gets dropped whenever RAG is on.

**Bottom line:** RAG strengthens our advantage (trustworthy, verified quotes) but doesn't touch our weakness (search breadth and recency). As Zaed said, it will be very important, especially once search pulls in more papers and for citation intelligence.

## Claude + PubMed connector results

All three questions run on **Haiku 5.5**, Claude's smallest model. Our pipeline uses Haiku for search planning and Sonnet for reading and writing.

**Q1: Telehealth and hypertension**
- **2 searches:**
  - "telehealth hypertension", **sorted by publication date** (the connector's search has a date-sort option, which is how it found 2026 papers);
  - "telemonitoring blood pressure systematic review", sorted by relevance.
- **1 batch fetch of 10 abstracts.** It left out an off-topic sleep apnea paper, as our pipeline also did.
- 7 PMIDs cited: 28332506, 37499595, 34199019, 31855113, 37311173, 42018662, 43233511.
- **All 7 checked against PubMed: real, on topic, and the numbers match.**
  - 46 RCTs and "about 4 mm Hg": the abstract says 3.99.
  - "About 8 mm Hg" across six trials: the abstract says -8.x.
  - "About 5.7 mm Hg": the abstract says 5.731.
  - "6 to 12 months": the abstract says 6 or 12.
- **No exact quotes.** It paraphrases each finding and adds a DOI link.
- Cautious: a "Caveats" section notes modest effects and heterogeneity, and says the results "do not establish that video telehealth by itself lowers BP."
- Populations: pregnancy and postpartum kept separate, and the urban studies labeled.
- **Recency:** a "Newer work" section with 2026 papers (a 2026 review and the HYPERCARE trial protocol, with its planned analysis date).
- No "abstracts only" or "not medical advice" note.

**Q2: Stroke deaths in rural adults over 80**
- **4 searches**, adjusted as it went:
  - "telehealth AND stroke AND rural AND hypertension", sorted by date;
  - "telemedicine AND stroke mortality AND rural";
  - "telestroke AND mortality";
  - "telehealth hypertension stroke death older adults rural", limited to 2015 onward.
- **2 batch fetches,** 20 and then 10 articles, so about 30 papers screened.
- **It also ran 4 small Python scripts** (Claude's code tool) to sort through the large results and pull out the results sections of the key studies. "Ran 4 commands" refers to these.
- Opened with **"Short answer: No direct evidence."** Gave the closest evidence (telestroke studies, a rural China mHealth trial) with each study's limits, plus a "What's missing" section. Said "I did not run a full systematic search."
- 5 PMIDs cited: 33646272, 31780246, 29345529, 40146698, 37772661.
- **All 5 checked against PubMed: real, on topic, and the numbers match.**
  - 153,272 patients, mean age 78.8.
  - 13.1% vs 13.6% mortality, a difference of 0.50 (CI 0.17–0.83).
  - OR 0.47 (CI 0.31–0.71).
  - 26 studies, 6,605 patients, ORs 1.21 and 1.08.
  - Ages 18–64.
- **One overstatement:**
  - **Body (correct):** in the body it says correctly that the Medicare study's *reperfusion* gains were largest among rural residents.
  - **Bottom line (overstated):** "the largest Medicare analysis ... suggests a small benefit for rural residents". The abstract shows lower mortality overall and bigger *treatment* gains for rural patients, but no mortality result for rural patients specifically. Writing claims straight from exact quotes, as our pipeline does, is meant to catch this kind of drift.
- **No exact quotes.** It paraphrases with DOIs. No "abstracts only" or "not medical advice" note.

**Q3: Recent SGLT2 studies**
- **1 search:** "SGLT2 inhibitors heart failure", limited to 2025 onward and sorted newest first, 20 results. Then **1 batch fetch of 12 abstracts.** No code scripts this time.
- **Answered the question as asked:** every cited paper is from late 2026 or 2027.
- **Honest about what it found:** "mostly small or mechanistic, with no large new outcome trial in this set." It also noted that it only covered the top 20 hits ("not an exhaustive review") and that electronic and print dates differ.
- Grouped papers into "heart failure-specific" and "adjacent populations".
- 12 PMIDs cited: 43166580, 43003330, 42988152, 43061285, 43219776, 43217123, 42928993, 42972883, 42967552, 43140233, 43021004, 43210383.
- **All 12 checked against PubMed: real, on topic, and the numbers match.** Examples:
  - 100 patients, median 4.0 vs 9.0, 51.1% vs 17.1%;
  - 2,052 hospitalizations, 56.1% vs 48.9%;
  - OR 0.74, HR 0.87, HR 0.35, 2.59%.
- **One internal contradiction:** it says "PMIDs 43219776 onward were not fetched," but 43219776 was the second paper in its fetch, and it cites that paper with correct numbers. A small slip, but the kind a reader can't catch without checking.
- **No exact quotes.** No "abstracts only" or "not medical advice" note.

## Side-by-side summary

| Check | Ours | Claude + connector (Haiku 5.5) |
|---|---|---|
| Searches / papers read | Always 3 searches / 8 papers | Q1: 2 / 10; Q2: 4 / about 30; Q3: 1 / 12. It adjusts to the question |
| Real citations, accurate numbers | Yes (only verified claims shown) | **Yes, all 24 citations checked correct** |
| Exact quotes a reader can check | **Yes, every claim** | No. Paraphrases with DOI links |
| Overstatements or slips | None found | 2 small ones (Q2 bottom line, Q3 "not fetched" contradiction) |
| Populations separated | Yes | Yes |
| Admits weak evidence | Yes | Yes |
| States limits | **Yes, a footer every time** | Partly (Q2, Q3 mention search limits; never "abstracts only" or "not medical advice") |
| Recency | **No.** No dates, relevance-only search | **Yes.** Date filters and date sorting, 2026–2027 papers |
| Adaptive search | No. Fixed plan | **Yes.** Changes queries, adds date filters, uses code to sort results |

## Conclusion

**Are our features better than Claude's PubMed connector? Partly.** We're better on trust, and they're better on search.

- **The free connector is better than we assumed.** Even on Claude's smallest model, all 24 citations were real and every number we checked was correct. It searches adaptively, uses date filters, and reads more papers than our pipeline.
- **Our advantage is verifiability.** Every claim we show comes with an exact quote that our Verifier has checked against the abstract, and every answer states its limits. The connector paraphrases, and in 2 of 3 answers it made a small slip (an overstated bottom line, a contradiction) that a reader couldn't catch without checking the papers. For researchers who need to trust and cite the result, that difference matters.
- **Our weaknesses are fixable:**
  1. Pass the year to the Extractor and Writer.
  2. Add date sorting and date filters to `search_pubmed`.
  3. Let the pipeline search again when evidence is thin, or let Claude drive the search.
  4. Fix the Verifier's number false alarms ("0·71", "15,989").

**What this means for ResearchIQ:** don't compete on search. Combine the connector's kind of search with our verification. Concretely:
- **Make our Verifier an MCP tool** (`verify_claims`) and ship it in a plugin with a skill that tells Claude to quote first, verify, and state its limits.
- **Users can keep Anthropic's free PubMed connector for searching.** We add the verification layer and citation intelligence (supporting vs. contradicting papers), which neither the connector nor our current pipeline has.
- This answers the tier question from `src/mcp/business/pricing_research.md`: instead of charging for access (abstracts, full papers, databases), we'd charge for trust (verified quotes, stated limits) and citation intelligence (supporting vs. contradicting studies).

**Caveats:**
- Only 3 questions.
- Our pipeline was run both without and with RAG (see "Our pipeline rerun with RAG on").
- Claude ran on Haiku 5.5; a larger model might do even better.
- Worth repeating on the full test question set.
