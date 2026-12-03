---
name: workflow
description: "Script-driven interactive engineering loop (/workflow). Manages menus, task resume, and user-selected skill bindings."
---

All menus, state (`.temp/workflow/state.json`), and skill bindings (`.agents/workflow.json`) are managed by `python3 <skill-dir>/scripts/workflow_state.py`.

1. **Always stay in the Choice UI loop**: Every turn inside `/workflow` must end by calling `ask_question` / `AskUserQuestion` with the script's exact `question` and `options` (no extra options). The **only** way to exit `/workflow` is when the user selects `🛑 Exit`. If the user types custom input (`Write-in` or chat) at any gate/menu, answer or apply the revision while staying in that same state, then re-present the active menu/gate.
2. **Loop Entry**: Run `workflow_state.py menu`. If `needsSetup` is `true`, ask `setupPrompt` via multi-select, then run `setup --skills <selected...>`. Present `menu` (`Resume`/`Discard Task`/`Implement`/`Fix Bug`/`Refactor Code`/`Settings`/`Exit`).
3. **Task Flow**: On `Implement`/`Fix Bug`/`Refactor Code`, if unspecified, run `gate task`, then `start --mode <m> --title "<t>" --phase <p>`. Always run `update --phase <gate1|gate2|phase3|post>` before each step/gate. Run `skills --phase <requirements|implement|verify>` at each phase, read returned `SKILL.md` files, and use each skill's gate (or `gate gate1`/`gate2`) before editing. After executing, run `update --phase post` then `gate post` (`✅ Done` runs `verify` + `complete` + loops to step 2; `🛑 Exit` ends `/workflow`). On `Resume`, if `resumeGate` is set, run `gate <resumeGate>` immediately without redoing completed work.
4. **Settings**: Run `gate settings` in a loop until `Go Back` using `add-skill`, `remove-skill`, or `npx skills update -p -y`.
