# ResearchIQ Pricing and Setup Research

December 20, 2026. Follows up on `everygen_research.md`. This covers competitor pricing, what "full papers" and "all databases" can actually mean, a proposed setup and tiers, running costs, and Claude's connector rules.

Research only, not legal advice. Anything about licenses or commercial use needs a legal review before launch.

## Summary

**Zaed's question:** should we do (A) one tier for abstracts and one for full papers, or (B) PubMed full papers as one tier and a higher tier for all databases?

**Short answer: build the tiers around what we add, not around access to papers.**

1. **Anthropic already gives Claude users free PubMed access.** Claude has a free PubMed connector, made by Anthropic, that searches PubMed and fetches full text from PubMed Central when it's available. Anyone with Claude can get PubMed abstracts and the free full text without paying us.
2. **"Full papers" can only mean open-access papers.** About 4.1M PubMed papers (around 10%) have licenses that clearly allow use in a paid product. Paywalled papers need a separate deal with each publisher, and those deals are enterprise contracts with no public prices.
3. **"All databases" isn't possible right now.** Scopus, Embase, Web of Science, Cochrane and CINAHL all need negotiated enterprise contracts. We can add the free, open databases (Europe PMC, ClinicalTrials.gov, Crossref, CORE, and others once their terms are confirmed).
4. **What people pay for is what competitors add on top of the papers.** scite.ai already sells "supporting vs. contrasting citations" (our citation intelligence idea) inside Claude for $12–20/month. Our edge has to be the verified quotes, citation intelligence and biomedical focus, not access.

**Recommendation:** Option A is closer, but redefine it:
- **Free tier:** limited questions.
- **Pro tier:** our features (citation intelligence, verified evidence summaries, open-access full text, extra open databases).
- **"All databases":** a later enterprise or institutional option, not a launch tier.

Details below.

## 1. Competitor pricing

| Product | Free tier | Paid tiers (monthly / per month billed yearly) | What they charge for | Inside Claude? |
|---|---|---|---|---|
| **scite.ai** | Account, but no MCP | Basic $20 / $12; Pro $50 / $40; Team $40–50 per seat | Smart Citations (supporting vs. contrasting), citation alerts. Basic includes 250 MCP credits a month; Pro includes 2,500 plus the API | **Yes**, verified Claude connector (April 2026). Needs a paid plan or trial |
| **Elicit** | Unlimited search, summaries, chat with papers | Pro $49; Scale $229; Enterprise custom | Systematic-review workflows, big reports, API. **MCP needs Pro ($49)** | **Yes**, Claude directory connector |
| **Consensus** | Search plus limited AI use | Pro about $20 / $12; Deep about $65 / $45 *(unverified, from aggregators)* | More AI use, Deep Search. **40% off for students** | **Yes**, Claude directory connector |
| **OpenEvidence** | **Free for verified US clinicians** | No consumer plan | Funded by pharma and device ads, plus enterprise and EHR deals | No |
| **SciSpace** | About 100 credits | Premium $20 / $12; higher tiers $70–160 *(partly unverified)* | Credits, better models | Not checked |
| **Semantic Scholar** | Free | None | Nothing | Free community MCP servers exist |
| **Anthropic PubMed connector** | **Free** | None | Nothing: search, PMC full text, related articles | **Yes**, made by Anthropic |

**Takeaways**
- **The market price is about $12/month billed yearly, or $20 monthly.** scite, Consensus and SciSpace all sit there, so $15 is right in the middle.
- **Competitors charge for features and volume, not search.** Basic search and summaries are free almost everywhere.
- **scite is our closest competitor.** It already sells citation stance inside Claude at $12–20, with capped MCP use. We'd need to win on biomedical depth (PubMed-native search, verified quotes, clinical trials) and a more generous allowance.
- **MCP access is usually a premium feature.** Elicit charges $49 for it, and scite caps it. Full MCP access at $15 would undercut both.
- **Clinicians expect free.** OpenEvidence is free for verified clinicians, so our likely buyers are researchers, students and industry, not doctors.
- **Plan a student discount and a team tier.** Students commonly get 40% off or pay about $10, and team plans run $40–50 per seat.

## 2. What "full papers" and "all databases" can mean

**PubMed in numbers**

| Group | Approx. count | Can a paid product use the full text? |
|---|---|---|
| All of PubMed | about 40M records | Abstracts only. NLM advises legal review for commercial use |
| PubMed Central (free to read) | about 11.8M | Only some, see below |
| Commercially licensed open access (CC0, CC BY, CC BY-SA, CC BY-ND) | **about 4.1M** (Jan 2025 count) | **Yes**, with attribution. BY-ND may limit summaries, so check with a lawyer |
| Non-commercial open access (CC BY-NC and its variants) | about 1.6M | **Probably not** in a paid product |
| Author manuscripts (NIH and other funders) | about 1.4M | Unclear. Needs legal review |
| Everything else in PMC | the rest | No, publisher copyright. Show metadata and link out |

**Paywalled papers** (Elsevier, Springer Nature, Wiley): commercial use needs a separate deal with each publisher. None publishes prices, and the deals are aimed at pharma and AI companies. A user's own university subscription doesn't license *our* server to fetch papers for them.

**Databases**

| Source | Free API? | OK for a paid product? |
|---|---|---|
| Europe PMC | Yes | Yes, per staff on its forum (formal terms not confirmed). Per-article licenses still apply |
| ClinicalTrials.gov | Yes | Government data, generally reusable (terms not confirmed) |
| Crossref | Yes | Generally yes. A paid tier is offered for production use |
| CORE | Free tier | Yes, with conditions. Faster tiers are paid |
| OpenAlex | Free key with a daily budget | Data reportedly CC0 (to confirm) |
| Unpaywall | 100k calls a day | Commercial terms unclear. Ask the company that runs it |
| Semantic Scholar | Yes | **No by default.** Commercial use needs an expanded license |
| Scopus, Embase (Elsevier) | Paid or negotiated | Only through a commercial deal, no public price |
| Web of Science (Clarivate) | Trial only | Through sales, no startup option found |
| Cochrane (Wiley) | Non-commercial only | Through a private offer or a Wiley AI-rights deal |
| CINAHL (EBSCO) | Only for EBSCO customers | No route found for startups |

**What this means for the two options**
- **Option B overpromises.** "PubMed full papers" would really mean about 10% of PubMed, and "all databases" needs enterprise contracts we don't have.
- **Option A works if tier 2 is described honestly:** "open-access full text where the license allows, plus more open sources," with links out for everything else.
- **Full text alone isn't worth charging for,** because Anthropic's free connector already fetches PMC full text. It's worth including in Pro as part of the package, not as the reason to pay.

## 3. Proposed ResearchIQ setup (based on the Everygen pattern)

1. **One hosted address,** added in Claude under Settings → Connectors → Add custom connector, or through an "Add to Claude" button.
2. **Sign in with a ResearchIQ account** (OAuth, no API keys). The sign-in is how we know which plan someone is on.
3. **A plugin with a skill,** which is Anthropic's supported way to give Claude workflow instructions. The skill holds the research workflow: search, read, quote first, verify, write. Anthropic's review rejects tool descriptions that try to direct Claude's behavior, so the instructions belong in the skill. This is the harness from `src/agents/harness/README.md`.
4. **Tools**
   - **Research:** search, get abstract or open full text, find citing papers, check claims (our verifier), clinical trials.
   - **Account:** "my plan and usage."
   - Every tool needs a title and a read-only/destructive label for the directory.
5. **Ask before premium actions,** like Everygen's quote-first step. For example, "this uses your monthly deep-check allowance, OK?"
6. **A simple website** for sign-up, billing and docs. It also needs a privacy policy, which the directory requires.

## 4. Proposed tiers

| Tier | Price | Includes |
|---|---|---|
| **Free** | $0 | About 10 questions a month (Lujayn's "first 10 messages" idea), PubMed abstracts, verified quotes |
| **Pro** | **$15/month, or about $12/month billed yearly** | Fair-use questions, **citation intelligence** (support vs. contradict), verified evidence summaries, open-access full text where the license allows, Europe PMC and ClinicalTrials.gov |
| **Student** | about $9/month (40% off Pro) | Pro, with a .edu email |
| **Team / Lab** (later) | about $40/seat | Pro plus shared collections and admin billing |
| **Institutional** (future) | custom | Paid databases, either through publisher deals or the institution's own access |

**Why this shape**
- **It charges for our value, not for PubMed access**, which Claude already gives away free.
- **$12–15 matches the market** (scite, Consensus, SciSpace), and including MCP access undercuts Elicit's $49.
- **It doesn't promise databases we can't get.**
- **It leaves room to grow** into teams and institutions.

**Credits or flat tiers?** Flat tiers with a fair-use limit fit better, because our cost per question is very low (see section 5). Everygen uses credits because every video costs it real money. We could add credits later if paid databases end up charging us per lookup.

## 5. Running costs (estimates)

**Assumptions**
- Each user asks about 100 questions a month.
- The user's own Claude plan pays for all AI tokens.
- PubMed is free.

| | 50 users | 500 users | 5,000 users |
|---|---|---|---|
| Hosting (e.g. Render) | $25 | $85 | $375 |
| Database (Supabase) | $25 | about $33 | about $137 |
| Sign-in (Supabase Auth) | $0 | $0 | $0 |
| Monitoring, email, domain | about $1 | about $50 | about $90 |
| **Infrastructure total** | **about $51** | **about $168** | **about $602** |
| Revenue at $15 | $750 | $7,500 | $75,000 |
| **Margin after payment fees** | **85–87%** | **89–92%** | **91–93%** |

**Payment options**
- **Stripe** takes about 6% of a $15 subscription, but we'd handle sales tax ourselves.
- **Paddle** or **Stripe Managed Payments** take about 8–9%, but handle sales tax and VAT worldwide. That's probably worth it for a small team.

**What could raise costs**
- **PubMed's rate limit.** All requests come from our one server, so at a few thousand users we'd need caching and a free NCBI API key (10 requests per second instead of 3), or ask NCBI for a higher limit.
- **Full text.** Storing and indexing full papers instead of abstracts multiplies storage and processing by roughly 50–100x. This is a reason to fetch full text on demand rather than storing it.
- **The RAG database** grows with usage. It needs pruning or compression at scale.

## 6. Claude plan requirements and the connector directory

**Who can use ResearchIQ**
- Every Claude plan can add custom connectors, including Free (limited to one).
- They work on the web, desktop and the mobile apps.
- On Team and Enterprise plans, an owner has to add the connector first.

**Getting listed in Claude's directory**
- Anyone on a paid Claude plan can submit through Anthropic's developer portal.
- Submissions are scanned automatically and approved by default as a "Community" connector. Anthropic may also do a slower "Verified" review.
- I found no listing fee, but that's not confirmed.

**Requirements**
- OAuth sign-in, a privacy policy (missing one means immediate rejection), docs and a support contact.
- Every tool needs a title and read-only/destructive labels, and must work with valid input.

**Rules that affect us**
- **"Your server must call your own first-party APIs, or APIs you legitimately proxy."** We pass PubMed data through, so confirm this is acceptable.
- **No ads or sponsored content,** so an OpenEvidence-style ad model wouldn't be allowed.
- **Collect only the data needed,** and don't log extra conversation content.
- **Medical content:** general research and educational information is allowed. Diagnosis or treatment advice for individuals is high-risk and needs human review. We should stay clearly on the research side.
- **Not stated:** whether paid connectors that need a vendor account are allowed in the directory. The submission form asks about required accounts and plans, which suggests they are, but confirm.

## Open questions to confirm

1. **Anthropic** (mcp-review@anthropic.com):
   - Is a PubMed-backed server OK under the first-party API rule?
   - Are paid connectors fine in the directory?
   - Is there any listing fee?
2. **Lawyer or license review:**
   - Commercial use of CC BY-ND articles, author manuscripts, and abstracts.
   - Whether non-commercial articles can be processed inside the user's own Claude.
3. **Data providers:** Semantic Scholar (expanded license), Unpaywall and OpenAlex commercial terms.
4. **Team decisions:**
   - The exact free-tier limit.
   - Whether to offer a student discount at launch.
   - Stripe or Paddle.
   - Whether to build citation intelligence before launch, since it's our main reason for people to pay.

## Sources

**Competitors** (read December 20, 2026)
- scite: https://scite.ai/pricing, https://scite.ai/blog/scite-claude-connector, https://docs.scite.ai/mcp/overview
- Elicit: https://elicit.com/pricing, https://claude.com/marketplace/connectors/elicit
- Consensus: https://consensus.app/.well-known/pricing.md, https://claude.com/marketplace/connectors/consensus
- OpenEvidence: https://www.healthcaredive.com/news/openevidence-free-hospital-ehr-integrations/876440/
- Anthropic PubMed connector: https://claude.com/marketplace/connectors/pubmed, https://claude.com/resources/tutorials/using-the-pubmed-connector-in-claude

**Full text and databases**
- PMC: https://pmc.ncbi.nlm.nih.gov/tools/textmining/, https://pmc.ncbi.nlm.nih.gov/about/copyright/, https://pmc.ncbi.nlm.nih.gov/tools/pmcaws/
- PMC open-access license counts: https://link.springer.com/article/10.1186/s13063-025-08741-w
- NLM data use: https://www.nlm.nih.gov/databases/download.html
- NCBI API keys: https://www.ncbi.nlm.nih.gov/books/NBK25497/
- Europe PMC: https://groups.google.com/a/ebi.ac.uk/g/epmc-webservices/c/cZLnV1JhCj8
- Unpaywall: https://unpaywall.org/api/v2, https://www.unpaywall.org/legal/terms-of-service
- Semantic Scholar: https://api.semanticscholar.org/license
- Elsevier: https://www.elsevier.com/about/policies-and-standards/text-and-data-mining, https://dev.elsevier.com/commercial_scopus.html
- Springer Nature: https://www.springernature.com/text-and-data-mining
- Web of Science: https://developer.clarivate.com/apis/wos-starter

**Costs**
- https://render.com/pricing, https://supabase.com/pricing, https://stripe.com/pricing
- https://support.stripe.com/questions/managed-payments-pricing, https://www.paddle.com/pricing

**Claude**
- https://support.claude.com/en/articles/11175166-getting-started-with-custom-connectors-using-remote-mcp
- https://claude.com/docs/directory/publish.md
- https://claude.com/docs/connectors/building/submission.md
- https://claude.com/docs/connectors/building/review-criteria.md
- https://support.claude.com/en/articles/13145358-anthropic-software-directory-policy
- https://claude.com/docs/plugins/build.md
- https://www.anthropic.com/legal/aup
