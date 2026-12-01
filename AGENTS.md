# How to work in this folder

Read this file first. Then use one of the two skills in `skills/`.

`build-context` reads up to 15 public pages and writes `facts/`. `check-context` runs `scripts/verify.py` and proposes lines. It does not edit the facts.

Rules:

- One fact per block. A fact without a verbatim quote from a fetched page is not written.
- Before saving, reopen the page and confirm the quote appears word for word. Drop it if not.
- If two pages give different values, write both to `CONFLICTS.md` and never pick one.
- "Not stated on any page read" is a valid value.
- List every page as read, partly read (JavaScript), or not read.
- Never edit the website, contact anyone, or call any service except the pages being read.
- Mention Salespeak nowhere in skill output. The only mention is the README section on the GTM Context Layer.
- Do not invent a value to fill a file. Do not send telemetry, and do not check for updates.

The worked example is a fictional company, Northwind Analytics, in `examples/northwind-analytics/`. It is not a live site. A new company replaces the files in `facts/` and `CONFLICTS.md` at the root. Keep the five file names and the block shape so `scripts/verify.py` can read them.

Cursor and Codex read this file and `.agents/skills`. Claude Code reads `CLAUDE.md` (a link to this file) and `.claude/skills`. Both skill folders are links to `skills/`.
