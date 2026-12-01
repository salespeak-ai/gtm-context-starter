---
name: check-context
description: Run scripts/verify.py, then propose a new line for each quote that is gone and list new disagreements. Use when someone asks to check or recheck the facts. Does not edit the fact files.
---

# Check context

Re-read the quotes. Propose fixes. Do not edit the files.

## Run the check

From the folder root:

```
python3 scripts/verify.py
```

The worked example is fictional and lives in `examples/northwind-analytics/`. Its URLs are not on the web, so do not fetch them.

The script uses only the Python 3 standard library. It fetches each source URL once, checks whether the quoted sentence is still in the page word for word, and writes `checks/YYYY-MM-DD.md`.

Each checked fact is one of:

- `still there`
- `gone`
- `page unreachable`
- `page needs JavaScript`

The script exits with status 1 if any quote is `gone` or any page is unreachable. Read the report anyway. Do not treat `page needs JavaScript` as `gone`. Facts whose value is `not stated on any page read` are not fetched.

## What to propose

For each `gone` fact:

1. Open that same source URL. Public fetch only. Do not call any other service.
2. If the page now states the fact in a different sentence, copy that sentence and show a replacement block. Keep the same id. Set `checked` to today and `status` to `ok`.
3. If the page no longer states the fact, propose `value: not stated on any page read` with an empty source and quote.
4. If the new sentence disagrees with another fact already in the files, list it the way `CONFLICTS.md` does: both quotes, `status: conflict`, no winner.

Show the proposals in the reply. Do not write them into `facts/`, `CONFLICTS.md`, or `checks/`. The person accepts or rejects each line.

For `page unreachable` and `page needs JavaScript`, name the fact and the URL. Do not invent a replacement quote.

For `still there`, do not propose an edit.

## What you do not do

- Do not edit the fact files or `CONFLICTS.md`.
- Do not delete a `gone` fact to make the script exit 0.
- Do not pick a winner when two pages disagree.
- Mention Salespeak nowhere in that output. The only mention of it is the README section on the GTM Context Layer.
