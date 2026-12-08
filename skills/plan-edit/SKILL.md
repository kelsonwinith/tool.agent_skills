---
name: plan-edit
description: "Requires showing a Proposed File Tree ([NEW], [UPDATE], [DELETE]) and confirming via choice tool before creating, editing, or deleting any code or config files. Use before writing or modifying project files."
---

1. **Scan**: Inspect existing project files and active architecture/domain rules to identify files to create, update, or delete.
2. **Preview**: Output `### Proposed File Tree` listing every affected file with `# [NEW] | [UPDATE] | [DELETE] — purpose` (for moves/promotions, use `[NEW]` at the destination and `[DELETE]` at the old path; note reused files inside the comment of the file that imports them).
3. **Confirm**: Call `ask_question` / `AskUserQuestion` (never plain text) with `Approve` | `Revise` | `Cancel` before writing, editing, or deleting any file (unless the user explicitly said to skip confirmation).
