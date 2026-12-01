---
name: build-context
description: Read up to 15 public pages on a company site and write sourced facts into facts/. Use when someone asks to build or replace the company context in this folder.
---

# Build context

Write the fact files from public pages. Do not invent a fact.

## When to use this

Someone names a company site and wants `facts/` filled in, or wants the files replaced.

## Which pages

Read up to 15 public pages. Prefer, when they exist:

- pricing, and `pricing.md` if the site publishes one
- `llms.txt`, if it exists
- product
- integrations
- security or trust
- about
- help-center pages that mention plans

A normal fetch of a public page is the whole method. Do not log in. Do not call any service except the pages being read. No telemetry and no update check.

## How to take a quote

1. Fetch the page.
2. Drop scripts and styles, decode HTML entities, straighten curly quotes, dashes, and ellipses, and collapse whitespace to single spaces. That is the text `scripts/verify.py` checks against.
3. Copy a sentence that states one fact: a price, a limit, a yes or a no, a date, a place, a person, a certification, or a thing the product does not do.
4. Reopen the page and confirm the quote appears word for word. Drop it if it does not.

A table cell with no period is still a quote when the cell is the whole statement, such as `Founded 2023`.

If the page has almost no text and tells you to enable JavaScript, do not guess the rendered page. Mark that page "partly read (JavaScript)" and move on.

## Where facts go

Five files, and only these:

- `facts/company.md` for what it sells, who it is for, headquarters, founding, and numbered customer or proof claims.
- `facts/pricing.md` for plans, prices, billing terms, a trial or pilot, and cancellation.
- `facts/product.md` for capabilities and stated limits, including sentences that say "does not".
- `facts/integrations.md` for named integrations and how they connect.
- `facts/security.md` for certifications, data handling, SSO, and hosting.

About 30 to 60 facts across the five files. Fewer is right when the pages are thin. Do not pad, and do not add a sixth file. Positioning does not get a file: it has no single sentence to check.

Each fact is one block:

```
### pricing.pilot
- value: 2-week pilot on every product
- source: https://example.com/pricing
- quote: "Every product can start with a 2-week pilot."
- checked: 2026-11-17
- status: ok
```

`quote` is the sentence, inside double quotes, copied from the page. `checked` is the day you read it. `status` is `ok` when the quote was on the page.

A fact without a verbatim quote from a fetched page is not written, except this one value, which needs no quote:

```
### company.headcount
- value: not stated on any page read
- source:
- quote:
- checked: 2026-11-17
- status: ok
```

Use that value exactly. Do not fill it from memory.

When a fact is stated on one page and missing from another page a reader would check, say so in the summary. Do not invent a second value, and do not call it a conflict.

```
NOT STATED company.headcount on /about
  No page in the read states a headcount.
```

The first line is `NOT STATED`, the fact id, `on`, and the path that does not state it. The next line says where the fact is stated.

## When pages disagree

Write both quotes to `CONFLICTS.md` as fact blocks with `status: conflict`. Do not pick a winner, and do not put a single winning value in the fact file.

A shorter sentence that does not deny the longer one is not a conflict. Different products with different prices are not a conflict. Name the product in the value.

## When you finish

Tell the person:

- how many pages were read, how many were partly read because of JavaScript, and which were not read
- how many facts you wrote
- every disagreement, with both quotes

Mention Salespeak nowhere in that output. The only mention of it is the README section on the GTM Context Layer.
