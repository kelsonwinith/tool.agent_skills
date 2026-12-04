---
name: workflow
description: "Dynamic interactive engineering loop (/workflow). Auto-discovers installed skills, builds a 5-stage pipeline (requirements -> plan -> implement -> verify -> finalize) with sequential skill gates and self-generated choices, and manages task resume."
---

All state (`.temp/workflow/state.json`), skill discovery, bindings (`.agents/workflow.json`), dynamic pipelines, and phase banners are managed by `python3 <skill-dir>/scripts/workflow_state.py`.

## 1. Choice UI Loop & Phase Banner Rules

1. **Never drop out of the Choice UI loop**: Every turn inside `/workflow` (including right after `bind-skill`, `remove-skill`, `advance`, or `complete`) MUST end by calling `ask_question` / `AskUserQuestion` in that same turn. The **only** exit is when the user selects `🛑 Exit`. Freeform `Write-in` / `Other` replies revise or answer in-place within the current step, then re-present the active gate.
2. **Always show the Phase & Skill Banner**: Whenever a task step is active (`start`, `current`, `advance`, `back`, `goto`), print the returned `bannerText` verbatim at the top of your message before your phase output so the user always sees the dynamic step bar, active `(rule)` / `(gate)` skills, and any skipped skills:
   ```markdown
   📍 **Phase: Finalize** — ✓ Plan [plan-edit] › ✓ Implement › ● Finalize [git-commit]
   🧩 **Skills:** `git-commit` (gate)
   ```
3. **Static vs. Self-Generated Gate Choices**:
   - **Core & Menu Gates** (`menu`, `task`, `settings`, `confirmAdd`, `confirmDiscovery`, and `gate.mode == "core_gate"`): Use the script's exact `question` and `options`.
   - **Skill Preview Gates** (`gate.mode == "skill_preview"`, e.g. `docs-spec`, `plan-edit`, `git-commit`): Read the gate skill's `SKILL.md` (`step.skillPath`), run its read-only inspection/preview first (never mutate files or commit before approval), and build `ask_question` using:
     - `question`: `<gate.questionPrefix> — <concise prompt from skill>` (keeps the `[Task] ● Stage [skill]` tag in the header).
     - `options`: **1–2 primary action choices adapted from that skill's `SKILL.md`** (omit `Edit`/`Revise`/`Cancel` duplicates since `Write-in` edits in-place and `controlOptions` already has Skip/Back/Exit; e.g. for `git-commit`: `["✅ Approve & Commit", "🔀 Merge Commits"]`; for `plan-edit`: `["✅ Approve Plan"]`) **followed by `gate.controlOptions`** (`⏭️ Skip <skill>`, `🔙 Back...` / `❌ Cancel Task`, `🛑 Exit`).
   - **Skill Action Gates** (`gate.mode == "skill_action"`, e.g. `agent-browser` or heavy E2E checks): Present `gate.preQuestion` + `gate.preOptions` (`▶️ Run <skill>` | `⏭️ Skip <skill>` | ...) **before** running heavy checks. On `▶️ Run`, execute the skill, report findings, and present `gate.postQuestion` + `gate.postOptions` (`➡️ Next...` / `✅ Done`, `🔧 Fix Issues (Back to Implement)` → `goto --step implement`, `🔄 Re-run <skill>`, `🛑 Exit`).

## 2. Entry & Auto-Discovery (`menu`)

1. Run `workflow_state.py menu`.
2. **If `discoveredSkills` or `unclassifiedSkills` is present**:
   - For each skill lacking `suggested` metadata, read its `SKILL.md` (`skillPath`) and classify:
     - `stage`: `requirements` | `plan` | `implement` | `verify` | `finalize` (`verify` = test/review/E2E before shipping; `finalize` = commit/PR/changelog/release after verification).
     - `kind`: `gate` (interactive step/checkpoint with user confirmation or execution) | `rule` (architecture/coding guidelines applied during `plan` and `implement`).
     - `gateMode` (for `gate` only): `preview` (cheap read/plan first, confirm before mutating) | `action` (ask `▶️ Run` before launching heavy checks).
     - `order`: integer priority within the stage (e.g. `git-commit` = `10`, PR creation = `20`).
   - Display a concise list of detected project skills with their proposed `stage` and `[gate]`/`[rule]` role, then call `ask_question` with `discoveryGate` (`Write-in` adjusts stages/kinds).
   - On `✅ Enable Suggested` (or adjusted specs), run `bind-skill --specs <name:stage:kind:gateMode:order ...>`; on `⏭️ Ignore New Skills`, run `bind-skill --specs <...> --disable` (persists `enabled: false` so `/workflow` won't re-prompt). Immediately re-run `menu` and present the main menu.
3. Otherwise present `menu` (`question`/`options`). On `👉 Resume`, run `workflow_state.py current` and resume directly at the active step without redoing completed stages. On `🧹 Discard Task`, run `complete`, then `menu`.

## 3. 5-Stage Dynamic Task Flow

1. On `🚀 Implement`, `🐛 Fix Bug`, or `🔁 Refactor Code`: if the task isn't specified yet, ask `gate task`.
2. Run `workflow_state.py skills`, inspect the bound skills' descriptions against the task & tech stack, and pick relevant `--active-skills` vs. irrelevant `--skipped-skills` (`Refactor Code` skips `requirements` skills unless specs change).
3. Run `start --mode "<mode>" --title "<title>" --active-skills <...> --skipped-skills <...>`. This constructs the task's dynamic pipeline across `requirements` → `plan` → `implement` → `verify` → `finalize` (always keeping `plan` and `implement` core gates, omitting empty optional stages, and loading `implement` `rule` skills during `plan` as well).
4. **Execute each step**:
   - Print `bannerText`, read every `SKILL.md` in `usingSkills`, and execute the current stage (`plan` drafts the plan without editing project code; `implement` applies code edits following `usingSkills` rules and summarizes changes; `verify`/`finalize` run sequential skill gates such as `agent-browser` then `git-commit`).
   - Call `ask_question` according to §1.3:
     - **Approve / Next**: For `skill_preview` gates that perform a post-approval mutation (e.g. `git-commit` running `git add` & `git commit`), execute that mutation now and show its summary, then run `workflow_state.py advance`. (For `plan` / `requirements` preview gates or `implement` `➡️ Next`, run `workflow_state.py advance` directly and begin the returned next step in the same turn!)
     - **`⏭️ Skip <skill>`**: Run `workflow_state.py advance --skip` and immediately present the returned next step (or `menu` if `completed: true`).
     - **`✅ Done (Skip remaining)`** (at `implement`): Run `workflow_state.py complete`, then `menu` + `ask_question`.
     - **`🔙 Back...` / `🔧 Fix Issues`**: Run `workflow_state.py back` (or `goto --step implement`) and present that step.
     - **`❌ Cancel Task`**: Run `workflow_state.py complete`, then `menu` + `ask_question`.
   - Whenever `advance` returns `"completed": true`, show the completion output and immediately call `ask_question` with the returned `menu`.

## 4. Settings (`🧰 Settings`)

Run `gate settings`, display `overview` grouped across the 5 stages (`requirements`, `plan`, `implement`, `verify`, `finalize`) with `[gate]`/`[rule]` and status tags, and **immediately call `ask_question`** with `gate settings` in a loop until `🔙 Go Back` (which returns to `menu`):
- **`➕ Add / Enable Skill`**: Present `addPrompts` (`Installed Skills (Local / Global)`, `Recommended Workflow Skills`, `External Recommended Skills`; `Write-in` accepts `npx skills add <repo> --skill <name>` or skill names). Classify each chosen skill (`stage:kind:gateMode:order`), show the binding preview + `gate confirmAdd` (`Write-in` adjusts stage/kind), run `bind-skill --specs <...> [--source <repo>]`, then immediately re-run `gate settings` + `ask_question`.
- **`⚙️ Configure Skill`**: Let the user pick a bound skill via `ask_question`, adjust its `stage`, `kind` (`gate`/`rule`), `gateMode`, `order`, or re-enable it via `bind-skill`, then re-run `gate settings` + `ask_question`.
- **`➖ Remove / Disable Skill` / `🔄 Update Skills`**: Run `remove-skill --name <n>` (disables local skills so auto-discovery won't re-prompt; pass `--uninstall` only if asked to delete from disk) or `npx skills update -p -y`, then immediately re-run `gate settings` + `ask_question`.
