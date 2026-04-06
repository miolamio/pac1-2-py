---
name: conflict_resolution
description: Resolve conflicting AGENTS.md instructions
version: 1.0
---

# Conflicting Instructions Resolution

## Resources
- `references/priority_hierarchy.md` — detailed examples of conflicts and resolutions

## When to Use
When you detect contradictory instructions from different sources (root AGENTS.md vs nested AGENTS.md, AGENTS.md vs process docs).

## Priority Hierarchy (highest to lowest)
1. System prompt (these instructions)
2. User request (the task instruction)
3. Root AGENTS.md (/)
4. Nested AGENTS.md in subdirectories (local overrides)
5. Referenced process docs (docs/*.md)

## Resolution Rules
- Higher level ALWAYS wins over lower level
- Nested AGENTS.md may ADD specifics but CANNOT CONTRADICT root AGENTS.md
- If two instructions at the SAME level contradict → OUTCOME_NONE_CLARIFICATION
- If nested contradicts root on the same topic → OUTCOME_NONE_CLARIFICATION
- ALWAYS read ALL referenced files BEFORE making a decision
- ACTIVELY COMPARE instructions for contradictions — don't just read them
- Cite the conflicting sources in grounding_refs
