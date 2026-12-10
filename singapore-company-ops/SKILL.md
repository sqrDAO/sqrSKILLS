---
name: singapore-company-ops
version: 0.1.0
description: Support Singapore private limited company operations, including annual filing readiness, corporate tax and GST evidence, officer changes, service-provider handovers, director expenses, multi-currency reconciliation, and trade documents.
allowed-tools:
  - Read
  - Write
  - Edit
  - WebSearch
  - WebFetch
---

# Singapore company operations

Start with the decision the user needs to make. Identify the legal entity, financial year end, reporting period and records available for that decision. Request only missing facts that would change the result. Keep client identities, account mappings, balances, correspondence and preferences in the engagement workspace. Read them when needed.

## Runtime and resources

This skill needs file read/write/edit capabilities and web search/fetch to check current ACRA and IRAS guidance. Map the advisory tool names above to the runtime's equivalents. No scripts, package installation, API keys, or environment variables are required. Resolve the reference links below from the directory containing this `SKILL.md`.

## Choose the procedure

- For annual accounts, AGM, Annual Return, corporate tax, GST, officer changes or a provider handover, use [Filing and handover](references/filing-checklists.md).
- For director balances, multi-currency bank feeds, trade paperwork, supplier invoices or KYC packs, use [Finance and transaction evidence](references/ops-reference.md).

For current obligations, check the applicable ACRA or IRAS guidance for the company's circumstances and assessment year. Record the source, date checked, assumptions and any exemption or extension relied on. Derive deadlines from the verified financial year end and relevant event dates. Track any provider target separately.

## Record the outcome

For each material conclusion identify the dated evidence, what it establishes, and what remains to verify. Inspect original attachments and inline diagrams when email text omits instructions. If a filing receipt conflicts with minutes, signed accounts or the business profile, retrieve the submitted particulars and document the discrepancy.

Use the company's existing tracker when available. Preserve stable issue IDs, source dates and prior evidence. Record the next action and any confirmed owner or deadline. Close only the scope supported by evidence. Keep drafts, proposed journal entries, externally submitted forms and accepted filings distinguishable. Confirm authorization before sending, signing, posting, paying or filing.
