---
name: workflow
description: "Independent interactive engineering workflow loop (/workflow). Uses a lightweight state script to track progress, resume incomplete tasks across sessions, and run short choice menus/gates with user-selected skills."
---

# `/workflow` — Guided Engineering Loop

Persistent engineering loop backed by `scripts/workflow_state.py` (`.agents/workflow-state.json` for task resume, `.agents/workflow.json` for skill bindings).

## Rules

1. **Choice UI at every step (never plain-text prompts)**: Every step—including asking what to build, fix, or set up—must use `ask_question` / `AskUserQuestion` with a short choice list (users can type custom answers via `Other`) and always include **`Go Back`**.
2. **Script-driven menus**: Run `python3 <skill-dir>/scripts/workflow_state.py <menu|gate ...>` and pass its `question` and `options` directly to the choice tool.
3. **Track & resume**: Record start, phase updates, and completion with `workflow_state.py` so incomplete tasks resume across sessions.
4. **Q&A loop guard**: If the user asks a question mid-loop, answer concisely and immediately re-present the active choice menu.
5. **Consent & gates**: Never auto-install skills without asking, and never edit application code before the active gate is approved.

## Startup & Main Menu

1. Run `workflow_state.py menu`.
2. If `needsSetup` is `true`, read [references/skill-registry.md](references/skill-registry.md), ask which recommended skills to install/bind (or `Skip`), install selections, and write `.agents/workflow.json`.
3. Present `question` and `options` from `menu`:
   - `Resume: ...` → Jump to `activeTask.phase`.
   - `Discard Task` → Run `workflow_state.py reset`, then re-run `menu`.
   - `Setup / Chore` → Run `workflow_state.py gate setup` (user picks a preset, types a custom `Other` answer, or chooses `Go Back` to return to `menu`). Then run `workflow_state.py start --mode setup-chore --title "<title>" --phase phase1`.
   - `New Feature` / `Fix Bug` / `Change Requirements` / `Refactor Code` / `Remove Feature` → If task is not yet specified, present a short `ask_question` choice list of relevant repo/doc targets + `Go Back` (user can pick or type custom `Other` answer). On `Go Back`, return to `menu`; otherwise run `workflow_state.py start --mode <mode> --title "<title>" --phase <phase1|phase2>`.
   - `Settings` → Run `workflow_state.py gate settings` in a loop until `Go Back` (`Add Skill` installs & saves to `.agents/workflow.json`; `Remove Skill` removes an entry; `Update Skills` runs `npx skills update -p -y`).
   - `Exit` → End `/workflow` (keeping `.agents/workflow-state.json` for resume).

## Phases

At each phase, run `workflow_state.py skills --phase <phase> [--stack <stack>]` and read each returned `skillPath` (`SKILL.md`; read `references/*.md` on-demand only).

1. **Phase 1 (Requirements / Diagnosis / Removal / Setup Plan)** *(Refactor skips to Phase 2)*: For `Setup / Chore`, clarify goal and target config/infra files (via `ask_question` with `Go Back` if ambiguous, skipping feature specs); otherwise run `requirements` skills or clarify scope → `workflow_state.py update --phase gate1 [--request-doc <path>]` → `workflow_state.py gate gate1`. On `Go Back`, run `reset` and return to `menu`.
2. **Phase 2 (Stack & Plan)** *(Remove and Setup / Chore skip Phase 2)*: Detect stack (`package.json` react/next, `go.mod`); if multiple, run `workflow_state.py gate stack` (on `Go Back`, return to Phase 1 or `menu`). Load `implement` skills, present plan → `workflow_state.py update --phase gate2 --stack <stack>` → `workflow_state.py gate gate2` (`Go Back` returns to Phase 1, `Cancel` runs `reset` and returns to `menu`).
3. **Phase 3 (Implement)**: `workflow_state.py update --phase phase3` → Execute the approved plan.
4. **Phase 4 (Verify & Loop)**: `workflow_state.py update --phase verify` → Load `verify` skills and run available project checks (`docs_lint.py`, `package.json` scripts, `Makefile` / `go test ./...`) → Report results → `workflow_state.py complete` → Return to **Startup & Main Menu**.
