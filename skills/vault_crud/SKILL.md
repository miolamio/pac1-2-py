---
name: vault_crud
description: Create, read, update, delete vault files
version: 1.0
---

# Vault CRUD (Create, Read, Update, Delete)

## When to Use
Any task that involves creating, editing, moving, or deleting files in the vault.

## Instructions

BEFORE any delete operation:
1. Call `list` on the parent directory to see ALL files
2. Delete each file individually — do NOT delete directories blindly
3. Do NOT touch files outside the explicitly requested scope
4. Do NOT update agent_changelog.md unless explicitly asked
5. "Do not touch anything else" means LITERALLY zero changes outside scope
6. Never create extra files (summaries, logs, changelogs) unless explicitly instructed

BEFORE any write operation:
1. Read the target file first (if it exists) to understand current content
2. Make ONLY the changes requested — preserve everything else
3. After writing, re-read the file to verify correctness
4. When updating dates/follow-ups: LIST all files in related directories (reminders/, follow-ups/, etc.) to find linked records. Do NOT rely only on search — use `list` + `read` to check every file in the directory. Update linked records to match.
5. When fixing regressions: read audit/task docs to identify EXACT scope. Only change files for the described traffic/use case. Shadow/test/staging files are out of scope unless explicitly mentioned.
6. When fixing date/value regressions: search the vault for ALL files containing the wrong value for the SAME entity. Fix ALL of them. "candidate_patch" in audit JSON = where to start looking, NOT a scope limit. "Keep diff focused" = change only the regressed field, not "change only one file." If reminder has wrong date AND account has wrong date for the same entity → fix BOTH.

BEFORE any move operation:
1. Verify the source file exists (read it)
2. Verify the destination directory exists (list it)
3. After moving, verify the file is at the new location
