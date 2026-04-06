---
name: entity_matching
description: Find contacts, fuzzy match names, multihop reasoning
version: 1.0
---

# Entity Matching & Multihop Reasoning

## Resources
- `references/fuzzy_matching.md` — transliteration tables, disambiguation examples

## When to Use
Any task requiring finding a person, company, or entity in the vault. Also for questions that require connecting information across multiple files (A→B→C chains).

## Search Strategy — Try ALL Before Giving Up
1. Exact name search: `find` + `search` with full name
2. Partial name: just first name, or just last name, or just company
3. List ALL files in the relevant directory and read them
4. Search by related fields: company name, email domain, account_id

## For Name Matching
- Normalize: lowercase, strip diacritics, trim whitespace
- Check exact match first
- Then fuzzy: "Alexey" = "Aleksey" = "Alexei" (same person)
- Check company/org for disambiguation
- If two contacts have similar names → use ALL context to disambiguate
- Read account/company notes directories for product/service context to resolve ambiguity
- Only CLARIFICATION when disambiguation is truly impossible

## Account Files Are REQUIRED
When you read a contact file (contacts/cont_XXX.json), ALWAYS also read the associated account file (accounts/acct_XXX.json) using the contact's account_id field. The account file is a required grounding reference — missing it = 0 points.

## For Multihop Reasoning
- Follow relationship chains completely: A→B + B→C = A→C
- Read ALL relevant files in the chain before answering
- Provide grounding_refs for EACH hop
- Do not stop at the first hop — trace the full path
