# gtm-context-starter

Repository: [salespeak-ai/gtm-context-starter](https://github.com/salespeak-ai/gtm-context-starter). MIT license.

Your pricing, plan limits, integrations and security answers, written down once,
with every fact tied to the page and the exact sentence it came from. Then a
script that tells you when that sentence changes or disappears.

Works in Claude Code, Cursor and Codex. No account, no API key. The only
network calls are the page fetches your own agent makes.

## Why bother

Your site bot, your SDR agent and whatever Claude project someone on the team
set up all answer buyer questions about price and integrations. Each one
quotes the first page it finds. When pricing changes, the help center, the old
comparison page and the AI files don't change with it, and the agents keep
quoting them.

## What a run looks like

Northwind Analytics is a fictional company. The pages, facts, and sentences
below were written for this example. They are not a live site, and they are
not Salespeak.

```
Read 7 pages (0 partly read: JavaScript). Wrote 27 facts. 2 conflicts.

CONFLICT pricing.pro
  /pricing/     "Pro is $80 per user per month when billed annually."
  /docs/plans/  "Pro is $60 per user per month, billed month to month."
  -> Two prices for Pro. Not resolved.

CONFLICT security.soc2
  /security/      "Northwind Analytics has completed SOC 2 Type II."
  /integrations/  "SOC 2 Type II is not complete. The audit is scheduled for next year."
  -> One page says the audit is done. The other says it is not. Not resolved.
```

The full example is in [`examples/northwind-analytics/`](examples/northwind-analytics/).

![30-second run](docs/demo.gif)

## Start

```bash
git clone https://github.com/salespeak-ai/gtm-context-starter acme-facts
cd acme-facts
```

Open the folder in Claude Code, Cursor or Codex and say:

```
Build the context for acme.com
```

It reads up to 15 public pages, writes `facts/`, and lists disagreements in
`CONFLICTS.md`. Correct anything it got wrong by editing the files. They're
plain Markdown.

## Keep it honest

```bash
python3 scripts/verify.py
```

It re-opens every source page and checks that each quoted sentence is still
there, word for word. This catches a quoted sentence that was deleted or
changed. It does not catch a contradiction where the old sentence stays and
new text elsewhere disagrees.

Catching contradictions across pages is what the Salespeak GTM Context Layer does.

Results go to `checks/<date>.md`. `checked` is how many pages actually came
back. A run that checked nothing is not a success: if any page is unreachable,
or any quote is gone, the script exits non-zero.

```
41 facts  ·  40 checked  ·  37 still there  ·  2 gone  ·  1 page unreachable  ·  1 page needs JavaScript
gone  pricing.starter.price  https://acme.com/pricing
gone  security.soc2  https://acme.com/security
page unreachable  pricing.enterprise  https://acme.com/pricing/enterprise
page needs JavaScript  security.trust_center  https://acme.com/trust
```

Then ask your agent to "check the context." For each fact that's gone, it finds
what the page says now and proposes a new line. You accept or reject. It never
changes a fact by itself.

`.github/workflows/weekly-check.yml` runs the tests every Monday and uploads
the log. The example company is not on the web, so the job does not fetch it.
Point the job at `python3 scripts/verify.py` once `facts/` has real URLs. A
disappeared sentence then fails the run, and GitHub emails you. GitHub turns a
scheduled workflow off after 60 days with no commit on the repo. If you let
the job commit `checks/`, that commit keeps the schedule from going quiet. If
it has been turned off, open the Actions tab and enable it again.

## What's in a fact

```markdown
### pricing.starter
- value: Starter is $40 per user per month, billed monthly
- source: https://northwind.example/pricing
- quote: "Starter is $40 per user per month, billed monthly."
- checked: 2026-11-23
- status: ok
```

No quote, no fact. If no page says it, the file says "not stated on any page
read." It doesn't guess.

## What it doesn't read

- Decks, Google Drive, Notion, or anything behind a login. Those pages are recorded as "not read."
- Text a site builds with JavaScript (many trust centers). Marked "needs JavaScript."
- Third-party sites: review sites, press, pricing aggregators.

## Use it with

**marketingskills** ([coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills))
drafts `.agents/product-marketing.md`, and the other skills in that repo read
that file. Point it at these facts so they quote a checked price instead of
guessing one. Add this at the top of `.agents/product-marketing.md`:

```
Checked prices, limits, integrations, and security answers are in facts/ from gtm-context-starter. Quote those sentences. Do not invent a newer price.
```

cargo-manifest: copy `facts/pricing.md` and `facts/security.md` into `context/global/`.

- **A full-site sweep:** [Same Page](https://github.com/salespeak-ai/same-page)
  reads your pages for contradictions without a facts file.
- **Any other agent:** paste the `facts/` files into its instructions or
  knowledge.

## What's the difference between a GTM context layer for account data and one for company knowledge?

"GTM context layer" is used for two different things.

An account-data layer holds records about the companies and people you sell
to: contacts, deals, buying signals and history. It helps an agent decide who
to approach and when.

A company-knowledge layer holds facts about your own business: what you sell,
how pricing works, how you position it, what you support and what you don't,
your security answers, and the proof behind each claim. It helps an agent say
the right thing once a buyer is asking.

The two don't overlap, and a sales agent that does both jobs needs both.

This repo is a small company-knowledge layer. `facts/` holds your own pricing,
limits, integrations and security answers, each tied to the page and the
sentence it came from.

Salespeak's GTM Context Layer is a company-knowledge layer too, not an
account-data layer. Salespeak's guide says it is built from the sources your
team chooses: a website crawl that is re-crawled daily, uploaded files, Q&A
entries and a shared Google Drive folder. When two sources disagree, it flags
the mismatch for a person to decide. It does not read CRM records today. The
guide is
[company truth vs. account data](https://salespeak.ai/gtm-context-layer/company-truth-vs-account-data/?utm_source=github&utm_medium=readme&utm_campaign=gtm-context-starter).

## When this stops being enough

This repo knows your public pages and what you put in `facts/`. It doesn't read
decks, Drive or internal docs, which is where a lot of disagreements live, and
it doesn't serve the facts to agents running somewhere else. You copy files.

We maintain this repo and sell the paid version of that job: the
[GTM Context Layer](https://salespeak.ai/gtm-context-layer/?utm_source=github&utm_medium=readme&utm_campaign=gtm-context-starter).
It builds context from your site (re-crawled daily), uploaded files, Q&A entries
and a shared Google Drive folder. It flags disagreements, and facts that have
gone too long without review, for a person to decide. It answers agents over MCP
(Claude, ChatGPT, Cursor), in Salesforce, and in HubSpot workflows and Breeze
agents. It starts at $2,000 a month, month-to-month, with no self-serve signup.
`facts/` is Markdown, which it accepts as an upload. Nothing in this repo needs
it.

## Data

No telemetry, no update checks, no calls to Salespeak. The skills are
instructions. Pages are fetched by the agent you run them in, under its terms.
`verify.py` fetches only the URLs in your `facts/` files.

## Maintained by

[Salespeak](https://salespeak.ai). Issues and pull requests are welcome. If it
gets something wrong on your site, open an issue with the page and the quote.

MIT License.
