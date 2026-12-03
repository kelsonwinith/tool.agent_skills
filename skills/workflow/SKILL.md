---
name: workflow
description: "Independent interactive engineering workflow loop (/workflow). Uses a lightweight state script to track progress, resume incomplete tasks across sessions, and run short choice menus/gates with user-selected skills."
---

# `/workflow` — Guided Engineering Loop

Generic, skill-agnostic workflow loop backed by `scripts/workflow_state.py` (`.temp/workflow/state.json` for task resume, `.agents/workflow.json` for user-configured skill bindings).

## Rules

1. **Choice UI at every step (never plain-text prompts)**: Every step—including clarifying what to implement, fix, or refactor—must use `ask_question` / `AskUserQuestion` with short choices (custom answers via `Other`) and **`Go Back`**.
2. **Script-driven menus**: Run `python3 <skill-dir>/scripts/workflow_state.py <menu|gate ...>` and pass its `question` and `options` directly to the choice tool.
3. **Track & resume**: Record start, phase updates, and completion with `workflow_state.py` so incomplete tasks resume across sessions.
4. **Q&A loop guard**: If the user asks a question mid-loop, answer concisely and immediately re-present the active choice menu.
5. **Skill independence**: Each bound skill owns its own domain rules and confirmation gate. If a loaded skill has a confirmation step, use it directly as the phase gate via short choices + `Go Back` (never ask twice). Never auto-install skills without asking.

## Startup & Main Menu

1. Run `workflow_state.py menu`.
2. If `needsSetup` is `true`, read [references/skill-registry.md](references/skill-registry.md), ask which recommended skills to install/bind (or `Skip`), install selections, and write `.agents/workflow.json`.
3. Present `question` and `options` from `menu`:
   - `Resume: ...` → Jump to `activeTask.phase`.
   - `Discard Task` → Run `workflow_state.py reset`, then re-run `menu`.
   - `Implement` / `Fix Bug` / `Refactor Code` → If task is unspecified, run `workflow_state.py gate task` (`Go Back` + `Other` write-in only—do not invent extra task options); then run `workflow_state.py start --mode <mode> --title "<title>" --phase <phase1|phase2>`.
   - `Settings` → Run `workflow_state.py gate settings` in a loop until `Go Back` (`Add Skill` installs & saves to `.agents/workflow.json`; `Remove Skill` removes an entry; `Update Skills` runs `npx skills update -p -y`).
   - `Exit` → End `/workflow` (keeping `.temp/workflow/state.json` for resume).

## Phases

At each phase, run `workflow_state.py skills --phase <phase>` and read each returned `skillPath` (`SKILL.md`).

1. **Phase 1 (Scope & Requirements)** *(Refactor skips to Phase 2)*:
   - For `Implement`, inspect the codebase/docs to determine whether it is a new feature, an update/requirement change to an existing feature, a removal, or an infra/repo setup.
   - Follow any `requirements`-phase skills (skipping feature specs if it's purely an infra/repo setup) or clarify scope via `ask_question` + `Go Back` → `workflow_state.py update --phase gate1` → confirm via skill gate or `workflow_state.py gate gate1`.
2. **Phase 2 (Plan)** *(Skip if removal or pure infra setup with no code plan)*: Follow any `implement`-phase skills matching the workspace → `workflow_state.py update --phase gate2` → confirm via skill gate or `workflow_state.py gate gate2`.
3. **Phase 3 (Execute)**: `workflow_state.py update --phase phase3` → Execute the approved plan.
4. **Phase 4 (Verify & Loop)**: `workflow_state.py update --phase verify` → Follow any `verify`-phase skills (or run available project checks) → `workflow_state.py complete` → Return to **Startup & Main Menu**.
