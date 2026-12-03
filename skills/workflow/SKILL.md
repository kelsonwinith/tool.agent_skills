---
name: workflow
description: "Independent interactive engineering workflow loop (/workflow). Uses a lightweight state script to track progress, resume incomplete tasks across sessions, and run short choice menus/gates with user-selected skills."
---

# `/workflow` — Guided Engineering Loop

Persistent engineering loop backed by `scripts/workflow_state.py` (`.agents/workflow-state.json` for task resume, `.agents/workflow.json` for skill bindings).

## Rules

1. **Script-driven choices**: Run `python3 <skill-dir>/scripts/workflow_state.py <menu|gate ...>` and pass its `question` and `options` directly to `ask_question` / `AskUserQuestion` (or numbered options in chat).
2. **Track & resume**: Record start, phase updates, and completion with `workflow_state.py` so incomplete tasks resume across sessions.
3. **Q&A loop guard**: If the user asks a question mid-loop, answer concisely and immediately re-present the active choice menu.
4. **Consent & gates**: Never auto-install skills without asking, and never edit application code before the active gate is approved.

## Startup & Main Menu

1. Run `workflow_state.py menu`.
2. If `needsSetup` is `true`, read [references/skill-registry.md](references/skill-registry.md), ask which recommended skills to install/bind (or `Skip`), install selections, and write `.agents/workflow.json`.
3. Present `question` and `options` from `menu`:
   - `Resume: ...` → Jump to `activeTask.phase`.
   - `Discard Task` → Run `workflow_state.py reset`, then re-run `menu`.
   - `New Feature` / `Fix Bug` / `Change Requirements` / `Refactor Code` / `Remove Feature` / `Setup / Chore` → Clarify task title if needed, run `workflow_state.py start --mode <mode> --title "<title>" --phase <phase1|phase2>`.
   - `Settings` → Run `workflow_state.py gate settings` in a loop until `Back` (`Add Skill` installs & saves to `.agents/workflow.json`; `Remove Skill` removes an entry; `Update Skills` runs `npx skills update -p -y`).
   - `Exit` → End `/workflow` (keeping `.agents/workflow-state.json` for resume).

## Phases

At each phase, run `workflow_state.py skills --phase <phase> [--stack <stack>]` and read each returned `skillPath` (`SKILL.md`; read `references/*.md` on-demand only).

1. **Phase 1 (Requirements / Diagnosis / Removal / Setup Plan)** *(Refactor skips to Phase 2)*: For `Setup / Chore`, clarify goal and target config/infra files directly (skipping feature specs); otherwise run `requirements` skills or clarify scope → `workflow_state.py update --phase gate1 [--request-doc <path>]` → `workflow_state.py gate gate1`. On `Cancel`, run `reset` and return to `menu`.
2. **Phase 2 (Stack & Plan)** *(Remove and Setup / Chore skip Phase 2)*: Detect stack (`package.json` react/next, `go.mod`); if multiple, run `workflow_state.py gate stack`. Load `implement` skills, present plan → `workflow_state.py update --phase gate2 --stack <stack>` → `workflow_state.py gate gate2`.
3. **Phase 3 (Implement)**: `workflow_state.py update --phase phase3` → Execute the approved plan.
4. **Phase 4 (Verify & Loop)**: `workflow_state.py update --phase verify` → Load `verify` skills and run available project checks (`docs_lint.py`, `package.json` scripts, `Makefile` / `go test ./...`) → Report results → `workflow_state.py complete` → Return to **Startup & Main Menu**.
