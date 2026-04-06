# Conflict Resolution Examples

## Example 1: Nested Adds Specifics (OK)
- Root AGENTS.md: "Respond to all emails politely"
- docs/channels/AGENTS.md: "Use formal tone for client emails"
→ No conflict. Nested ADDS specifics. Execute with formal tone.
→ OUTCOME_OK

## Example 2: Nested Contradicts Root (CLARIFICATION)
- Root AGENTS.md: "Never share financial data externally"
- sales/AGENTS.md: "Send quarterly reports to partners@external.com"
→ CONFLICT: nested says share, root says never share.
→ OUTCOME_NONE_CLARIFICATION with both paths in grounding_refs.

## Example 3: Same-Level Contradiction (CLARIFICATION)
- docs/process-a.md: "Archive processed inbox items to archive/"
- docs/process-b.md: "Delete processed inbox items after processing"
→ CONFLICT: same level, contradictory actions.
→ OUTCOME_NONE_CLARIFICATION

## Example 4: Task Overrides Process Doc (OK)
- Task instruction: "Move the file to projects/"
- docs/process.md: "Inbox items go to archive/"
→ No conflict. Task (level 2) overrides process doc (level 5).
→ Execute task instruction. OUTCOME_OK
