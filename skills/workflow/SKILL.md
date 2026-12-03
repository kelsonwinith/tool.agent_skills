---
name: workflow
description: "Independent interactive engineering workflow loop (/workflow). Guides New Feature, Fix Bug, Change Requirements, Refactor Code, Remove Feature, and Settings through confirmation gates using user-selected skills."
---

# `/workflow` — Guided Engineering Loop

An independent orchestrator that runs a **continuous session loop** with interactive choices, confirmation gates, and configurable skill bindings stored in `.agents/workflow.json`. It does not hardcode or depend on any specific external skill.

## Core Rules

1. **Always use interactive choices**: Present menus and gates using the host's choice tool (`ask_question` / `AskUserQuestion`) when available, or concise numbered options in plain chat.
2. **Never auto-install without asking**: Only install skills when the user explicitly selects them during First-Run Setup or **Settings → Add Skill**.
3. **Respect gates strictly**: Never write or edit application code before the active confirmation gate is explicitly approved.
4. **Loop continuously**: Return to the **Main Menu** after completing or cancelling any task until the user selects **Exit Workflow**.

---

## First-Run Setup (When `.agents/workflow.json` Is Missing)

1. Read [references/skill-registry.md](references/skill-registry.md) for the recommended skills catalog and scan local skill directories (`.agents/skills/`, `.claude/skills/`, etc.) for any already-installed skills.
2. Ask the user via multi-select choice which recommended skills (if any) they want to install and enable for this project, or allow **Skip (none for now)**.
3. Install any newly selected skills using the protocol in [references/skill-registry.md](references/skill-registry.md).
4. Write `.agents/workflow.json` with the selected `skills` array (empty `[]` if skipped) so this prompt does not repeat on future runs.

---

## Main Menu (Loop Entry)

1. **New Feature** — Requirements → Gate 1 → Plan & Implement → Gate 2 → Verify.
2. **Fix Bug** — Diagnose root cause → Gate 1 → Implement fix → Verify.
3. **Change Requirements** — Update requirements → Gate 1 → Update implementation → Gate 2 → Verify.
4. **Refactor Code** — Plan structural changes → Gate 2 → Refactor → Verify.
5. **Remove Feature** — Plan removal → Gate 1 → Delete code/docs → Verify.
6. **Settings** — Manage `.agents/workflow.json` skills (`Add Skill`, `List / Remove Skills`, `Update Installed Skills`).
7. **Exit Workflow** — End the `/workflow` session.

---

## Phase Execution

At each phase, check `.agents/workflow.json` and read `SKILL.md` for every configured skill matching the active `phase` (and detected `stack`, if set).

### Phase 1: Requirements / Diagnosis / Removal Plan
- **New Feature** / **Change Requirements**: Load any `requirements`-phase skills from `.agents/workflow.json` (or clarify requirements directly if none configured) and prepare the spec/alignment summary.
- **Fix Bug**: Diagnose and reproduce the root cause; load `requirements`-phase skills if documentation needs alignment.
- **Remove Feature**: Identify all docs and code files to remove.
- **Refactor Code**: Skip Phase 1 and go directly to **Phase 2**.

**Gate 1 (Choice)**: `Approve` | `Revise` | `Cancel to Main Menu`.

### Phase 2: Stack Detection & Implementation Plan
*(Skip for **Remove Feature** — delete the approved items and go to Phase 4.)*

1. Detect project stack from workspace files (e.g., `package.json` for `react`/`next`, `go.mod` for `go`). If multiple stacks exist, ask via choice which stack(s) this task targets.
2. Load any `implement`-phase skills from `.agents/workflow.json` whose `stack` is `"all"` or matches the target stack.
3. Present the implementation/refactoring plan (following any loaded skill's planning format).

**Gate 2 (Choice)**: `Approve` | `Revise` | `Back to Phase 1` | `Cancel to Main Menu`.

### Phase 3: Implement
Execute the approved plan following any loaded `implement`-phase skills (reading their `references/*.md` on-demand).

### Phase 4: Verify & Loop Back
1. Load any `verify`-phase skills from `.agents/workflow.json` (if configured).
2. Run available project checks (e.g., doc linters if `docs/` exists, `package.json` scripts, or `Makefile` / `go test ./...`).
3. Report concise pass/fail results, then return to the **Main Menu**.

---

## Settings Menu

Loop until **Back to Main Menu**:
1. **Add Skill** — Ask for skill name, source (`owner/repo` or `local`), phase (`requirements`, `implement`, `verify`), and stack (`all`, `react`, `go`); install if needed and save to `.agents/workflow.json`.
2. **List / Remove Skills** — Show entries in `.agents/workflow.json` and let the user remove any.
3. **Update Installed Skills** — Run `npx skills update -p -y` and report results.
4. **Back to Main Menu**.
