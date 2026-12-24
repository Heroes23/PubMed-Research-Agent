# Everygen MCP Research

December 19, 2026. Zaed asked how Everygen AI structures its MCP and subscriptions, so we can copy that approach for ResearchIQ. This is research only, with no code.

## What Everygen is

Everygen is an AI video, image and music generator that people use from inside Claude, ChatGPT or Cursor through MCP.

There are three separate companies using the name. All three are built almost the same way, which suggests this is the standard pattern:

| Site | What it says about itself |
|---|---|
| **everygen.ai** | "Everygen, formerly Viewmax." Probably the original. Two outside reviews describe it this way, and it has the most complete docs and pricing. |
| **everygen-ai.com** | Calls itself the "official EveryGen AI" site. Doesn't mention Viewmax. A GitHub repo backs it, but gives a slightly different address. |
| **everygenai.io** | Says it is independent of everygen.ai and Viewmax, and that accounts and plans don't carry over between them. |

## Their structure

1. **One hosted web address.** Users don't install anything.
   - In Claude: **Settings → Connectors → Add custom connector**, paste the URL, click Connect.
   - Some offer an "Add to Claude" button that fills this in automatically.
   - Claude Code: one `claude mcp add` command.
2. **Sign in with an Everygen account.** The first time, Claude opens a login page (OAuth). No API key, so it works for non-technical users.
3. **The MCP is one door into a normal product.** Each also has a website with an account, billing and a web studio. The connector and the website share the same account and credits.
4. **Two kinds of tools:**
   - **Product tools** (16–23 depending on the site): generate video, image, music, voiceover, captions, lip sync, upscaling, and so on.
   - **Account tools:** check credit balance, estimate cost, list past work.
5. **Quote before spending.** Claude shows the cost and asks before any paid action.
   - everygen-ai.com makes this a rule: `prepare_creation` returns a quote valid for 10 minutes, and nothing runs without an approved quote.
   - Failed jobs refund their credits.
6. **Works in several apps from the same address:** Claude (web, desktop, Claude Code), ChatGPT, Cursor, and in some cases VS Code and Codex.
7. **Extras on everygen-ai.com:** an "Agent Skills" page and a command-line tool, alongside the MCP.

## Their subscription style

All three use **credits on monthly or annual plans**, with big discounts for paying yearly.

**everygen.ai** (no free plan)

| Plan | Yearly | Monthly | Credits/month |
|---|---|---|---|
| Starter | $9/mo ($108/yr) | $24/mo | 200 |
| Pro | $19/mo ($228/yr) | $49/mo | 500 |
| Creator | $49/mo ($588/yr) | $139/mo | 1,000 |

- Top-ups: 50 credits for $10, up to 10,000 credits for $739. They last 90 days.
- Plan credits don't roll over.
- Example cost: a 5-second 720p video is about 10 credits.

**everygen-ai.com** (small free trial)

| Plan | Yearly | Monthly | Credits |
|---|---|---|---|
| Lite | $99/yr | $19/mo | 8,000 upfront + 10 daily |
| Basic | $199/yr | $29/mo | 19,000 upfront + 20 daily |
| Pro | $299/yr | $59/mo | 30,000 upfront + 50 daily |
| Ultra | $499/yr | $99/mo | 60,000 upfront + 100 daily |

**everygenai.io** (free plan)

| Plan | Yearly | Monthly | Credits |
|---|---|---|---|
| Free | $0 | $0 | 15 on day one + 5 daily |
| Lite | $238.80/yr | not stated | 9,050 upfront + 30 daily |
| Pro | $274.80/yr | $29.90/mo | 17,750 upfront + 50 daily |
| Ultra | $358.80/yr | $49.90/mo | 23,500 upfront + 100 daily |

**What they all have in common**
- The MCP is included in every paid plan, at the same prices as the website. No separate fee for using it inside Claude.
- Extras like top-up packs, daily bonus credits and free trials sit on top of the plans.
- **Who pays for what:** the user's own Claude plan pays for the chat, and Everygen only charges for its own expensive work (rendering video). This is the same split Zaed described for ResearchIQ.
- Users need a Claude plan that allows custom connectors. Pricing guides list these as paid plans; check Claude's pricing page for the current rules.

**Conflicts between sources** (worth knowing, not important)
- Creator yearly price: $49 on everygen.ai, $55 in one review.
- Tool counts: 16, 17, 18 or 23 depending on the site.

## What this means for ResearchIQ

1. **"No infrastructure" isn't quite right.** Everygen still runs a hosted server, user accounts and billing. That's much less than a full web app, but it isn't zero. This falls to Ayaan (hosting) and Zaed (billing and analytics).
2. **Credits may not fit us as well as simple tiers.** Everygen uses credits because every video costs it real money. Our costs are small:
   - PubMed is free.
   - The Claude reasoning runs on the user's plan.
   - RAG hosting is a modest fixed cost.

   So simple tiers might fit better, for example:
   - **Free:** a few searches a day, abstracts only.
   - **Pro, about $15/month:** citation intelligence, more databases, higher limits.

   Credits only make sense if paid databases charge us per lookup, which ties into the database-access research.
3. **Copy the account tools and the quote-first idea.** For example, a "check my plan and usage" tool, and "this will use a premium database, OK?" before anything that costs extra.
4. **"Agent Skills" (everygen-ai.com) matches our harness idea:** a skill that gives Claude the workflow, plus tools that do the work. See `src/agents/harness/README.md`.
5. **PubMed limits.** If everyone goes through our one hosted server, all PubMed requests come from us and share NCBI's limit: 3 requests per second, or 10 with a free NCBI API key. We should get a key before launch.
6. **Secure the name early.** Three companies fighting over "Everygen" is a warning. Get the domain and social handles for "ResearchIQ" before launch.

## Sources
- https://everygen.ai/mcp and https://everygen.ai/pricing
- https://everygen-ai.com/mcp and https://everygen-ai.com/pricing
- https://everygenai.io/mcp and https://everygenai.io/pricing
- https://github.com/bytevirts/everygen-mcp
- https://aiidelist.com/blog/everygen-mcp-guide (third-party guide)
- https://aituber.app/blog/everygen-mcp/ (review by a competitor)
- https://mcp.so/servers/everygen-ai-mcp-server
- https://www.eesel.ai/en/blog/claude-pricing
