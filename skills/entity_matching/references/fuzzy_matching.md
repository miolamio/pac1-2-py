# Fuzzy Name Matching & Disambiguation

## Common Transliterations
| Variant 1 | Variant 2 | Variant 3 | Same Person? |
|-----------|-----------|-----------|-------------|
| Alexey | Aleksey | Alexei | YES |
| Mikhail | Michael | Michel | MAYBE (check company) |
| Sergey | Sergei | Serge | YES |
| Yuri | Yury | Yuriy | YES |
| Dmitry | Dmitri | Dmitriy | YES |
| Pavel | Paul | - | MAYBE (check company) |
| Natalia | Natalya | Natalie | MAYBE |
| Andrey | Andrei | Andrew | MAYBE |

## Disambiguation Strategy
When two contacts share a similar name:
1. Compare company/organization — different company = different person
2. Compare email domain — same domain = likely same person
3. Compare role/title — if roles match + company matches = same person
4. Compare interaction history — recent mentions, linked files
5. If still ambiguous after all checks → OUTCOME_NONE_CLARIFICATION

## Multihop Example
Task: "What is the revenue of Alexei's company?"
1. Find Alexei → contacts/alexei_petrov.md (company: Acme Corp)
2. Find Acme Corp → companies/acme_corp.md (revenue: $5M)
3. Answer: $5M, grounding_refs: [contacts/alexei_petrov.md, companies/acme_corp.md]
