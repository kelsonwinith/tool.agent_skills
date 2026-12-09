---
name: workflow
description: "Dynamic interactive engineering loop (/workflow). Auto-discovers installed skills, builds a 5-stage pipeline (requirements -> plan -> implement -> verify -> finalize) with sequential skill gates and self-generated choices, and manages task resume."
---

All state (`.temp/workflow/state.json`), skill discovery, bindings (`.agents/workflow.json`), dynamic pipelines, and phase banners are managed by `python3 <skill-dir>/scripts/workflow_state.py`.

## 1. Independent Skills + `/workflow` Wrapper Overrides

Every bound skill remains completely independent and authoritative for its own workflow, scripts, and stage deliverables. Read and follow each active skill's `SKILL.md` as written, applying **only** these 4 `/workflow` wrapper overrides:

1. **Choice UI & Sub-Skill Gate Override**: Never end a turn inside `/workflow` with plain text, and **never** invoke a sub-skill's raw approval gate as-is. Whenever any active sub-skill defines an approval/confirmation checkpoint—whether plain text (*"wait for user confirmation"*, *"please review"*, *"ask questions"*) **or** its own `ask_question` / `AskUserQuestion` call with plain un-iconed options (such as `Approve | Revise | Cancel` or `Approve | Merge | Edit | Cancel`)—**`/workflow` intercepts and overrides it** into a single prettified, icon-prefixed `/workflow` `ask_question` call in that **same turn** (including right after `bind-skill`, `remove-skill`, `advance`, or `complete`). Never double-prompt (never fire the sub-skill's raw `ask_question` and then `/workflow`'s gate), and suppress any standalone approval gate inside a `rule` skill so the stage's owning `/workflow` gate handles confirmation once. The **only** exit is `🛑 Exit`. Freeform `Write-in` / `Other` input **never** exits `/workflow`: answer the question or apply the requested change/revision in-place, then immediately re-present the active menu (`workflow_state.py menu` + `ask_question`) or active gate in that same turn.
2. **Phase Banner Override**: Whenever a task step is active (`start`, `current`, `advance`, `back`, `goto`), print the returned `bannerText` verbatim at the top of your reply before the skill's output. Skill names appear **only** on the `🧩 **Skills:**` line—never after phase/stage names in the step bar, question titles, or option labels:
   ```markdown
   📍 **Phase: <Stage>** — ✓ <Prev> › ● <Stage> › ○ <Next>
   🧩 **Skills:** `<skill-a>` (rule), `<skill-b>` (gate)
   ```
3. **Stage Boundary Override**: Let each skill run its own scripts and create/update its own stage artifacts or documentation files on disk before confirmation whenever its `SKILL.md` instructs to do so. Hold off **only** on the post-confirmation mutation gated by that skill's own confirmation step, and never modify application source code before the `implement` stage.
4. **Gate Choice & Icon Prettification Override**:
   - **Icon Rule (All `/workflow` Prompts)**: Every option in every `ask_question` call inside `/workflow` MUST start with a single-codepoint leading emoji + space + concise Title Case label (e.g. `✅ Approve File Tree`, `🔀 Merge Commits`) **without** any skill name in the option or phase prefix. Use **only** single-codepoint emojis without `U+FE0F` variation selectors (`✅`, `🔀`, `🚀`, `📝`, `📦`, `⚡`, `🔍`, `⏩`, `🔙`, `❌`, `🛑`, `👉`, `🔧`, `🔄`, `🔁`)—**never** `U+FE0F` text-presentation symbols (like gear/play/next-track/pencil icons with variation selectors), and **never** pass bare icon-less option strings from a sub-skill.
   - **Core & Menu Gates** (`menu`, `task`, `settings`, `confirmAdd`, `confirmDiscovery`, and `gate.mode == "core_gate"`): Use the script's exact `question` and `options`.
   - **Skill Preview Gates** (`gate.mode == "skill_preview"`): Execute the sub-skill's `SKILL.md` up to its confirmation point (if it asks clarifying questions first, ask them via `ask_question` with `<gate.questionPrefix> — <question>` and icon-prefixed choices while staying on the current step; if it creates a request alignment doc, record `update --request-doc <path>`). Then **override the sub-skill's approval gate** with a single prettified `ask_question` call:
     - `question`: `<gate.questionPrefix> — <concise approval prompt>` (or `gate.question`; e.g. `[Add Auth] ● Plan — Approve proposed file tree?`, with no skill name in the title).
     - `options`: Convert the sub-skill's 1–2 real execution actions into icon-prefixed choices (starting from `gate.primaryOptions` / `gate.variantOptions`), **strip redundant `Edit` / `Revise` / `Modify` / `Skip` / `Cancel` options** from the sub-skill (since `Write-in` edits in-place and `gate.controlOptions` provides `⏩ Skip`, `🔙 Back...` / `❌ Cancel Task`, `🛑 Exit`), and append `gate.controlOptions`:
       - `docs-spec` (`Approve | Revise | Cancel`) → `["✅ Approve Spec", "⏩ Skip", "❌ Cancel Task", "🛑 Exit"]`
       - `plan-edit` (`Approve | Revise | Cancel`) → `["✅ Approve File Tree", "⏩ Skip", "🔙 Back to ...", "🛑 Exit"]`
       - `git-commit` (`Approve | Merge | Edit | Cancel`) → `["✅ Approve Commit", ...]` (1 commit) or `["✅ Approve Commits", "🔀 Merge Commits", ...]` (≥2 commits)
       - Any other sub-skill (e.g. `Create PR | Draft | Edit | Cancel`) → `["🚀 Create PR", "📝 Create Draft PR", *gate.controlOptions]` (or `gate.options` directly).
   - **Skill Action Gates** (`gate.mode == "skill_action"`): Present `gate.preQuestion` + `gate.preOptions` (`⚡ Run` | `⏩ Skip` | `🔙 Back...` | `🛑 Exit`) **before** running heavy checks. On `⚡ Run`, execute the skill (overriding any internal confirmation prompt with iconed options if one occurs), report findings, and present `gate.postQuestion` + `gate.postOptions` (`👉 Next...` / `✅ Done`, `🔧 Fix Implementation` → `goto --step implement`, `🔁 Refine Requirements` → `goto --step requirements`, `🔄 Re-run`, `🛑 Exit`).

## 2. Entry & Auto-Discovery (`menu`)

1. Run `workflow_state.py menu`.
2. **If `discoveredSkills` or `unclassifiedSkills` is present**:
   - For each skill lacking `suggested` metadata, read its `SKILL.md` (`skillPath`) and classify:
     - `stage`: `requirements` | `plan` | `implement` | `verify` | `finalize` (`verify` = test/review/E2E checks before shipping; `finalize` = commit/PR/changelog/release actions after verification).
     - `kind`: `gate` (interactive checkpoint with user confirmation or execution) | `rule` (architecture/coding guidelines applied inside `plan` and `implement`).
     - `gateMode` (for `gate` only): `preview` (prepare/create stage preview or artifacts first, confirm before gated action) | `action` (ask `⚡ Run` before launching heavy checks).
     - `order`: integer priority within the same stage (lower runs earlier, e.g. `10` then `20`).
   - Show the detected project skills with their proposed `stage` and `[gate]`/`[rule]` role, then call `ask_question` with `discoveryGate` (`Write-in` adjusts stages/kinds).
   - On `✅ Enable Suggested` (or adjusted specs), run `bind-skill --specs <name:stage:kind:gateMode:order ...>`; on `⏩ Ignore New Skills`, run `bind-skill --specs <...> --disable` (persists `enabled: false` so `/workflow` won't re-prompt). On `🔙 Go Back`, skip binding for now and present the main menu (`menu`). Immediately re-run `menu` and present the main menu.
3. Otherwise present `menu` (`question`/`options`). On `👉 Resume`, run `workflow_state.py current` and resume directly at the active step without redoing completed stages. On `🧹 Discard Task`, run `complete`, then `menu`. On `Write-in` / `Other` at `menu` (e.g. asking a question), answer or handle the request, then immediately re-run `workflow_state.py menu` and call `ask_question` with the main menu.

## 3. 5-Stage Dynamic Task Flow

1. On `🚀 Implement`, `🐛 Fix Bug`, or `🔁 Refactor Code`: if the task isn't specified yet, ask `gate task`.
2. Run `workflow_state.py skills`, inspect bound skills' descriptions against the task & tech stack, and select relevant `--active-skills` vs. irrelevant `--skipped-skills` (`Refactor Code` skips `requirements` skills unless specs change).
3. Run `start --mode "<mode>" --title "<title>" --active-skills <...> --skipped-skills <...>`. This builds the task's pipeline across `requirements` → `plan` → `implement` → `verify` → `finalize` (keeping `plan` and `implement` core gates, omitting empty optional stages, and inheriting `implement` `rule` skills during `plan`).
4. **Execute each step & Zero-Menu Refinement Loop**:
   - Print `bannerText`, read every `SKILL.md` in `usingSkills`, and execute the current stage (`plan` prepares the plan without editing source code; `implement` applies code changes following `usingSkills` rules and summarizes changes; other stages execute their sequential skill gates).
   - Call `ask_question` per §1.4:
     - **Approve / Variant Action / Next** (e.g. `✅ Approve...`, `🔀 Merge...`, `🚀 Create...`, `📝 Create Draft...`, `👉 Next...`): If the approved `skill_preview` gate has a post-confirmation action defined in its `SKILL.md` (such as `docs-spec` syncing matching tracked `docs/` files on approval, or `git-commit` committing as planned vs. merging into one commit), execute that post-confirmation action now and show its result, then run `workflow_state.py advance` and immediately present the returned next step (or `menu` if `completed: true`). Otherwise run `workflow_state.py advance` directly and begin the next step in the same turn.
     - **`⏩ Skip`**: Run `workflow_state.py advance --skip` and present the returned next step (or `menu` if `completed: true`).
     - **`✅ Done` / `✅ Done (Skip remaining)`** (at `implement`) or **`❌ Cancel Task`**: Run `workflow_state.py complete`, then `menu` + `ask_question`.
     - **Refining at `Implement` (or `Verify`) without extra menus**:
       - **Inline fix (`Write-in` / `Other` at `implement`, or `🔧 Fix Implementation` from `verify`)**: Apply localized code fixes right inside `implement` (after `goto --step implement` if coming from `verify`) and re-present the `implement` gate—no intermediate menu. If the `Write-in` text changes feature requirements/scope, jump directly to `goto --step requirements` and apply that change into the `requirements` stage immediately.
       - **`🔁 Refine Requirements`**: Run `workflow_state.py goto --step requirements` (rewinds to `● Requirements › ○ Plan › ○ Implement...`, dynamically activating `docs-spec` or core `requirements` at step `0` even if `requirements` was initially skipped or omitted). Print `bannerText`; if the user hasn't stated what to change yet, ask via `ask_question` (`<q_prefix> — What would you like to change in the requirements?`, options `["🔙 Back to Implement", "🛑 Exit"]`), refine the spec, confirm `requirements`, and walk the normal pipeline (`Requirements` → `Plan` → `Implement`) until satisfied.
     - **`🔙 Back to ...`**: Run `workflow_state.py back` (or `goto --step implement` for `🔙 Back to Implement`) and present that step.

## 4. Settings (`🧰 Settings`)

Run `gate settings`, display `overview` grouped across the 5 stages (`requirements`, `plan`, `implement`, `verify`, `finalize`) with `[gate]`/`[rule]` and status tags, and **immediately call `ask_question`** with `gate settings` in a loop until `🔙 Go Back` (returns to `menu`) or `🛑 Exit` (exits `/workflow`). **Every** sub-menu inside Settings (`addPrompts`, `gate confirmAdd`, `Configure Skill`, `Remove / Disable Skill`) must include `🔙 Go Back` (returns to the previous menu) and `🛑 Exit`:
- **`➕ Add / Enable Skill`**: Present `addPrompts` (`Installed Skills (Local / Global)`, `Recommended Workflow Skills`, `External Recommended Skills`; `Write-in` accepts `npx skills add <repo> --skill <name>` or skill names). Classify each chosen skill (`stage:kind:gateMode:order`), show the binding preview + `gate confirmAdd` (`Write-in` adjusts stage/kind), run `bind-skill --specs <...> [--source <repo>]`, then immediately re-run `gate settings` + `ask_question`.
- **`🔧 Configure Skill`**: Let the user pick a bound skill via `ask_question` (include `🔙 Go Back` and `🛑 Exit`), adjust its `stage`, `kind` (`gate`/`rule`), `gateMode`, `order`, or re-enable it via `bind-skill`, then re-run `gate settings` + `ask_question`.
- **`➖ Remove / Disable Skill` / `🔄 Update Skills`**: Let the user pick a skill via `ask_question` (include `🔙 Go Back` and `🛑 Exit`), run `remove-skill --name <n>` (disables local skills so auto-discovery won't re-prompt; pass `--uninstall` only if asked to delete from disk) or `npx skills update -p -y`, then immediately re-run `gate settings` + `ask_question`.
