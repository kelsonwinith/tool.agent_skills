# `/workflow` Ecosystem Skill — Implementation Plan

## 1. Goal & Overview

Create a portable, multi-agent `workflow` skill in `kelsonwinith/tool.agent_skills` (`skills/workflow/SKILL.md`) that turns `/workflow` into a self-bootstrapping engineering loop.

Instead of manually installing multiple skills or remembering which context/architecture skill to invoke for each phase, a user only needs `workflow`. The skill:
1. Runs in a **continuous session loop** starting from a main menu (`New Feature`, `Fix Bug`, `Change Requirements`, `Refactor Code`, `Remove Feature`, `Exit`).
2. **Auto-checks and auto-installs** any required downstream skills (`project-documentation`, `project-react-architecture`, `project-go-architecture`) at the project level via `npx skills add` and reads them immediately into context.
3. Enforces **structured confirmation gates** via interactive choices (`ask_question` / `AskUserQuestion`, or numbered choices in plain chat) before transitioning between Requirements, Architecture/File Tree, and Implementation.
4. Runs **automated verification** (documentation linters + project tests/build) before looping back to the main menu.

---

## 2. Planned Files

| File | Action | Purpose |
| :--- | :--- | :--- |
| `skills/workflow/SKILL.md` | `[NEW]` | Core `/workflow` state machine, menu loop, gate rules, stack routing, and verification protocol. |
| `skills/workflow/references/skill-registry.md` | `[NEW]` | Declarative registry mapping roles/stacks to skill names, source repo (`kelsonwinith/tool.agent_skills`), and detection rules; includes the `Ensure Skill Ready` commands. |
| `skills/project-documentation/SKILL.md` | `[UPDATE]` | Slim frontmatter `description` to 1-2 lines; delegate loop/gate control to `workflow` while keeping spec, Mermaid, glossary, and `docs/requests/` rules. |
| `skills/project-react-architecture/SKILL.md` | `[UPDATE]` | Slim ~1,500-char frontmatter `description` to 1-2 lines (saving ~300+ always-on tokens/turn); delegate gate/wait control to `workflow`. |
| `skills/project-go-architecture/SKILL.md` | `[UPDATE]` | Slim from 255 lines to ~100 lines by moving detailed rules/checklists into `references/` for on-demand loading. |
| `README.md` | `[UPDATE]` | Document the `workflow` skill as the recommended single-command entry point for the ecosystem. |

---

## 3. Continuous Session Loop & Workflow Modes

```mermaid
flowchart TD
    Start(["/workflow invoked"]) --> Menu{"Main Menu\n(Choose Workflow)"}
    Menu -->|New Feature| Req["1. Requirements\n(project-documentation)"]
    Menu -->|Change Requirements| Req
    Menu -->|Fix Bug| Diag["1. Diagnose & Reproduce\n(+ align docs if needed)"]
    Menu -->|Refactor Code| ArchPlan
    Menu -->|Remove Feature| Prune["1. Prune Docs\n(project-documentation §3)"]
    Menu -->|Exit| End(["Exit /workflow"])

    Req --> Gate1{"Gate 1: Confirm\nRequirements?"}
    Diag --> Gate1
    Prune --> Gate1

    Gate1 -->|Revise| Req
    Gate1 -->|Cancel| Menu
    Gate1 -->|Approve| Route{"Remove Feature?"}

    Route -->|Yes| DeleteCode["Delete Feature Code"]
    Route -->|No| Stack["Detect Stack\n(package.json / go.mod)"]
    Stack --> ArchPlan["2. Architecture & File Tree\n(React / Go / General)"]
    ArchPlan --> Gate2{"Gate 2: Confirm\nPlan / File Tree?"}

    Gate2 -->|Revise| ArchPlan
    Gate2 -->|Back to Req| Req
    Gate2 -->|Approve| Impl["3. Implement / Refactor"]

    Impl --> Verify["4. Verify\n(docs lint + project tests/build)"]
    DeleteCode --> Verify
    Verify --> Menu
```

### Workflow Mode Details

1. **New Feature**
   - Ensure `project-documentation` is installed & loaded.
   - Follow its workflow (Scan → Grill if unclear → Spec & Mermaid → Sync `docs/context.md` → Write `docs/requests/<NNN>-<title>.md`).
   - **Gate 1 (Choice)**: `Approve` / `Revise` / `Cancel to Menu`.
   - Detect stack → Ensure & load architecture skill → **Gate 2 (Choice)** on Proposed File Tree / Archetype Plan → Implement → Verify → Return to Main Menu.

2. **Fix Bug**
   - Diagnose and reproduce the root cause in the codebase.
   - Ensure `project-documentation` is installed & loaded; if the bug reveals a missing or outdated spec, update docs and write `docs/requests/<NNN>-<title>.md`.
   - **Gate 1 (Choice)**: Confirm root cause & fix plan (`Approve` / `Revise` / `Cancel to Menu`).
   - Detect stack → Ensure & load architecture skill → Implement fix → Verify → Return to Main Menu.

3. **Change Requirements**
   - Ensure `project-documentation` is installed & loaded.
   - Update affected `docs/features/<NNN>-<name>.md` and `docs/context.md`, then write comparison summary in `docs/requests/<NNN>-<title>.md`.
   - **Gate 1 (Choice)**: `Approve` / `Revise` / `Cancel to Menu`.
   - Detect stack → Ensure & load architecture skill → **Gate 2 (Choice)** on Proposed File Tree / Plan → Update implementation → Verify → Return to Main Menu.

4. **Refactor Code**
   - Detect stack → Ensure & load architecture skill (`project-react-architecture` / `project-go-architecture`).
   - Scan codebase and produce Proposed File Tree / refactoring plan.
   - **Gate 2 (Choice)**: `Approve` / `Revise` / `Cancel to Menu`.
   - Execute refactor → Verify → Return to Main Menu.

5. **Remove Feature**
   - Ensure `project-documentation` is installed & loaded.
   - Identify feature docs and code references to remove (§3 Removals).
   - **Gate 1 (Choice)**: Confirm removal list (`Approve` / `Revise` / `Cancel to Menu`).
   - Delete `docs/features/` file, prune doc references, remove code → Verify → Return to Main Menu.

---

## 4. Auto-Install Skill Ecosystem (`Ensure Skill Ready`)

Before any phase that requires a skill (`<skill-name>`), `/workflow` executes this 3-step check:

1. **Locate**: Check if `<skill-name>/SKILL.md` already exists in:
   - Project paths: `.agents/skills/`, `.claude/skills/`, `.cursor/skills/`, `.agent/skills/`
   - Global paths: `~/.agents/skills/`, `~/.claude/skills/`
2. **Auto-Install (if missing)**:
   - Run project-level installation non-interactively:
     ```bash
     npx skills add kelsonwinith/tool.agent_skills --skill <skill-name> -y
     ```
   - If `npx skills add` fails (e.g., offline, auth, or `npx` unavailable), report the exact error and present a choice: `Retry` / `Proceed without skill` / `Cancel to Menu`.
3. **Load Immediately**:
   - Read the resolved `<skill-name>/SKILL.md` directly from disk so its rules and workflows take effect immediately in the current session (even if the host agent only discovers skills at session start).

### Initial Skill Registry (`references/skill-registry.md`)

| Role / Trigger | Skill Name | Source |
| :--- | :--- | :--- |
| Requirements, Specs, Docs, Glossary | `project-documentation` | `kelsonwinith/tool.agent_skills` |
| Frontend (`package.json` with `react` / `next`) | `project-react-architecture` | `kelsonwinith/tool.agent_skills` |
| Backend (`go.mod`) | `project-go-architecture` | `kelsonwinith/tool.agent_skills` |

---

## 5. Stack Detection & Routing

During the Implement / Refactor phase:
1. Inspect workspace root (and common monorepo subdirs like `apps/`, `frontend/`, `backend/`, `web/`, `api/`):
   - **React / Next.js detected** (`package.json` contains `react` or `next`).
   - **Go detected** (`go.mod` exists).
2. Routing rules:
   - **Only React/Next.js** → Ensure & load `project-react-architecture`.
   - **Only Go** → Ensure & load `project-go-architecture`.
   - **Both detected (Fullstack)** → Present choice: `Frontend (React)` / `Backend (Go)` / `Fullstack (Both)`.
   - **Neither detected** → Proceed using general engineering best practices.

---

## 6. Interactive Choices & Confirmation Gates

- Always present choices using the agent's structured choice tool (`ask_question` in Antigravity, `AskUserQuestion` in Claude Code) when available, or a concise numbered choice list in plain chat.
- Never write or modify application code before the active gate is explicitly approved.
- Every gate includes a revision loop (`Revise`) and an escape hatch (`Cancel to Menu` or `Back to Requirements`).

---

## 7. Verification Phase

Before returning to the Main Menu after code/doc changes:
1. **Documentation Checks** (if `docs/` exists and `project-documentation` scripts are available):
   - Run `docs_lint.py` and `glossary_lint.py` from the installed `project-documentation` skill's `scripts/` directory.
2. **Code Checks** (if configured in the project):
   - React/TS: run available `typecheck` / `lint` / `test` / `build` scripts from `package.json`.
   - Go: run `go test ./...` (and `go vet ./...` / `go build ./...`).
3. Summarize pass/fail results concisely, then loop back to the **Main Menu**.

---

## 8. Token Optimization & Anti-Duplication Rules

1. **Slim Frontmatter Descriptions**: Keep `description` in `project-documentation`, `project-react-architecture`, and `project-go-architecture` to 1–2 concise sentences so they don't bloat the system prompt on every turn.
2. **Centralized Orchestration**: `workflow` owns the menu loop, confirmation gates, and transition prompts; sub-skills focus strictly on their domain rules without duplicating "wait for user confirmation" or questioning loops.
3. **Progressive Disclosure**:
   - Trim `project-go-architecture/SKILL.md` to ~100 lines, moving verbose rules/checklists into `references/`.
   - `workflow` loads only a sub-skill's `SKILL.md` initially and reads `references/*.md` on-demand only for the specific layer being implemented.
4. **Lazy Skill Installation**: Only check/install skills actually needed for the chosen workflow & detected stack (e.g., never install Go skills in a React-only repo).

---

## 9. Implementation Steps

1. Create `skills/workflow/references/skill-registry.md` with the skill registry table and `Ensure Skill Ready` command/path resolution rules.
2. Create `skills/workflow/SKILL.md` with frontmatter, continuous loop instructions, all 5 workflow modes, stack detection, dual confirmation gates, and verification steps.
3. Optimize `skills/project-documentation/SKILL.md`, `skills/project-react-architecture/SKILL.md`, and `skills/project-go-architecture/SKILL.md` (slim descriptions, deduplicated gates, progressive disclosure).
4. Update `README.md` to highlight `workflow` as the all-in-one entry point.
5. Review all modified/created `SKILL.md` files for clarity, token efficiency, and consistency.
