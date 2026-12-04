---
name: workflow
description: "Script-driven interactive engineering loop (/workflow). Manages menus, task resume, and user-selected skill bindings."
---

All menus, state (`.temp/workflow/state.json`), and skill bindings (`.agents/workflow.json`) are managed by `python3 <skill-dir>/scripts/workflow_state.py`.

1. **Always stay in the Choice UI loop**: NEVER end a turn with plain text—every turn inside `/workflow` (including right after any command like `add-skill`, `remove-skill`, or `update`) MUST end by calling `ask_question` / `AskUserQuestion` in that same turn with the script's exact `question` and `options` (no extra options). The **only** way to exit `/workflow` is when the user selects `🛑 Exit`. If the user types custom input (`Write-in` or chat), answer or apply the revision in that same state and re-present the active menu/gate.
2. **Loop Entry**: Run `workflow_state.py menu` and present `question`/`options` (`Resume`/`Discard Task`/`Implement`/`Fix Bug`/`Refactor Code`/`Settings`/`Exit`).
3. **Task Flow**: On `Implement`/`Fix Bug`/`Refactor Code`, if unspecified, run `gate task`, then `start --mode <m> --title "<t>" --phase <p>`. Always run `update --phase <gate1|gate2|phase3|post>` before each step/gate. For `Implement`, strictly follow **`requirements` (`skills --phase requirements` → `gate1`) → `implement` (`skills --phase implement` → `gate2`) → execute → `post`** (`Refactor Code` skips `requirements`). Read and apply **only** returned `SKILL.md` files relevant to the current task, and use each skill's gate (or `gate gate1`/`gate2`) before editing. On `✅ Done` at `gate post`, run `skills --phase verify`, `complete`, and loop to step 2; on `🛑 Exit`, end `/workflow`. On `Resume`, if `resumeGate` is set, run `gate <resumeGate>` immediately without redoing completed work.
4. **Settings**: Run `gate settings`, display its `overview` grouped by phase (`requirements`, `implement`, `verify`), and **immediately call `ask_question`** with `gate settings` (`question`/`options`) in a loop until `🔙 Go Back` (which returns to `menu`):
   - `➕ Add Skill`: Show `addPrompts` (multi-select; `Write-in` accepts pasted `npx skills add ...` or custom names), auto-assign each skill's phase, show the binding summary + `gate confirmAdd` (`Write-in` adjusts phases), then run `add-skill --names <name=phase ...> [--source <repo>]` and immediately re-run `gate settings` + `ask_question`.
   - `➖ Remove Skill` / `🔄 Update Skills`: Run `remove-skill` or `npx skills update -p -y`, then immediately re-run `gate settings` + `ask_question`.
