# 09. Testing and Next Steps

## Results so far
These were manual runs on November 28, 2026, mostly on one question: whether telehealth helps manage high blood pressure.

- Both PubMed tools returned live data.
- The agent chose its own search queries and which abstracts to read.
- Agent runs used 1 or 2 searches and read 5 or 6 abstracts.
- The two command-line runs that included the citation check passed it.
- The deployed chatbot worked.

Results varied between runs, including which studies were read.

On December 12, 2026, one telehealth question was run through both paths. The pipeline read 8 abstracts and kept all 8 proposed claims. The chatbot agent used 2 searches and passed the citation check. Claims were not compared with the full papers.

## Quality issues seen in summaries
| Issue | Why it matters |
|---|---|
| Pregnancy studies were mixed into a general answer | Different population. A prompt rule was added, and the next run listed them separately. |
| A "2 to 5 mm Hg in most pooled estimates" statement did not fit the other numbers in the same summary | A summary line can be unreliable even when citations pass |
| A publication year appeared, although the tool does not return years | It may not have come from the retrieved text |
| Kidney disease results were listed with the general adult results | Specific groups should be reported separately |

**Main lesson:** a retrieved citation does not prove an accurate claim.

## Not yet tested
- A question with weak or no direct evidence
- A set of 10 to 15 research questions
- Systematic claim-by-claim comparison with the abstracts
- Latency and cost per question
- The daily limit and busy message in the chat page
- A confirmed Docker build

There are no automated tests in the repository.

## To do
- [ ] Test a weak-evidence question, for example: *Does telehealth reduce stroke deaths in rural adults over 80 with high blood pressure?*
- [ ] Test 10 to 15 questions and record the results
- [ ] Return the publication year from `get_abstract`
- [ ] Tighten the rules for population groups and number summaries
- [ ] Improve the UI
- [ ] Rename `dockerfile` to `Dockerfile` and confirm a build
- [ ] Update the main `README.md`, which still describes the project as planned
- [ ] Record a demo

## Results template
| Question | Searches | Abstracts | Relevant? | Claims match? | Says when weak? | Notes |
|---|---|---|---|---|---|---|
| | | | | | | |
