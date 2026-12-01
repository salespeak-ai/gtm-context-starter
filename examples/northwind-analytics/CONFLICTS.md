# Conflicts

Northwind Analytics is fictional. This file is the example run dated 2026-11-23. The pages were written for the example. They are not a live website.

Both quotes are kept. Nothing here picks a winner, and the fact files do not either.

## Pro price

### conflict.pricing.pro.pricing_page
- value: The pricing page says Pro is $80 per user per month, billed annually.
- source: https://northwind.example/pricing
- quote: "Pro is $80 per user per month when billed annually."
- checked: 2026-11-23
- status: conflict

### conflict.pricing.pro.docs
- value: The plan-limits page says Pro is $60 per user per month, billed month to month.
- source: https://northwind.example/docs/plans
- quote: "Pro is $60 per user per month, billed month to month."
- checked: 2026-11-23
- status: conflict

These are two prices for the same plan. Not resolved.

## SOC 2 Type II

### conflict.security.soc2.security_page
- value: The security page says SOC 2 Type II is complete.
- source: https://northwind.example/security
- quote: "Northwind Analytics has completed SOC 2 Type II."
- checked: 2026-11-23
- status: conflict

### conflict.security.soc2.integrations_page
- value: The integrations page says SOC 2 Type II is not complete.
- source: https://northwind.example/integrations
- quote: "SOC 2 Type II is not complete. The audit is scheduled for next year."
- checked: 2026-11-23
- status: conflict

One page says the audit is done. The other says it is not. Not resolved.

## Pages

Read, in full (7). None were partly read. The text is in `pages/` in this folder.

- https://northwind.example/
- https://northwind.example/about
- https://northwind.example/pricing
- https://northwind.example/product
- https://northwind.example/integrations
- https://northwind.example/security
- https://northwind.example/docs/plans

Not read: pages behind a login, Google Drive, decks, and third-party sites.

## Not a conflict

Starter at $40 and Pro at either $80 or $60 are different plans. The Starter price does not decide the Pro price.
