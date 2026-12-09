#!/usr/bin/env python3
"""Unit tests for skills/workflow/scripts/workflow_state.py.

Run: python3 skills/workflow/scripts/tests/test_workflow_state.py
Uses only the Python standard library."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "workflow_state.py"


def make_skill(base_dir: Path, name: str, description: str = "Test skill description.") -> Path:
    skill_dir = base_dir / name
    skill_dir.mkdir(parents=True, exist_ok=True)
    md = skill_dir / "SKILL.md"
    md.write_text(
        f"---\nname: {name}\ndescription: \"{description}\"\n---\n\n# {name}\n",
        encoding="utf-8",
    )
    return md


def run_wf(cwd: Path, home: Path, *args: str) -> dict:
    env = dict(os.environ)
    env["HOME"] = str(home)
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise AssertionError(f"workflow_state.py {' '.join(args)} failed:\n{proc.stderr}\n{proc.stdout}")
    return json.loads(proc.stdout)


class WorkflowStateTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        self.proj = root / "project"
        self.home = root / "home"
        self.proj.mkdir()
        self.home.mkdir()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_auto_discovery_local_vs_global_and_ignore_persistence(self) -> None:
        local_skills = self.proj / ".agents/skills"
        global_skills = self.home / ".agents/skills"
        make_skill(local_skills, "workflow", "Self workflow skill")
        make_skill(local_skills, "code-clean", "Long-term maintainability & boy-scout refactoring")
        make_skill(local_skills, "code-typesafe", "Strict static type safety")
        make_skill(local_skills, "git-commit", "Atomic commits")
        make_skill(local_skills, "create-pr", "Create GitHub PR")
        make_skill(global_skills, "agent-browser", "Global E2E browser skill")

        # 1. Menu discovers local code-clean, code-typesafe, git-commit & create-pr, excludes workflow & global agent-browser
        menu1 = run_wf(self.proj, self.home, "menu")
        self.assertIn("discoveryGate", menu1)
        disc_names = {d["name"]: d for d in menu1["discoveredSkills"]}
        self.assertEqual(set(disc_names.keys()), {"code-clean", "code-typesafe", "git-commit", "create-pr"})
        self.assertEqual(disc_names["code-clean"]["suggested"]["stage"], "implement")
        self.assertEqual(disc_names["code-clean"]["suggested"]["kind"], "rule")
        self.assertIsNone(disc_names["code-clean"]["suggested"]["gateMode"])
        self.assertEqual(disc_names["code-typesafe"]["suggested"]["stage"], "implement")
        self.assertEqual(disc_names["code-typesafe"]["suggested"]["kind"], "rule")
        self.assertIsNone(disc_names["code-typesafe"]["suggested"]["gateMode"])
        self.assertEqual(disc_names["git-commit"]["suggested"]["stage"], "finalize")
        self.assertEqual(disc_names["git-commit"]["suggested"]["kind"], "gate")
        self.assertIsNone(disc_names["create-pr"]["suggested"])

        # 2. Enable code-clean, code-typesafe & git-commit, ignore create-pr
        run_wf(
            self.proj,
            self.home,
            "bind-skill",
            "--specs",
            "code-clean:implement:rule::10",
            "code-typesafe:implement:rule::10",
            "git-commit:finalize:gate:preview:10",
        )
        run_wf(self.proj, self.home, "bind-skill", "--specs", "create-pr:finalize:gate:preview:20", "--disable")

        # 3. Menu no longer nags with discoveryGate
        menu2 = run_wf(self.proj, self.home, "menu")
        self.assertNotIn("discoveryGate", menu2)

        # 4. Settings surfaces disabled local create-pr & global agent-browser in Installed Skills prompt
        settings = run_wf(self.proj, self.home, "gate", "settings")
        self.assertEqual(len(settings["overview"]["finalize"]), 2)
        installed_prompt = settings["addPrompts"][0]
        self.assertIn("Installed Skills", installed_prompt["question"])
        self.assertIn("create-pr (local)", installed_prompt["options"])
        self.assertIn("agent-browser (global)", installed_prompt["options"])

        # 5. Removing an enabled local skill disables it instead of re-triggering discovery
        run_wf(self.proj, self.home, "remove-skill", "--name", "git-commit")
        menu3 = run_wf(self.proj, self.home, "menu")
        self.assertNotIn("discoveryGate", menu3)

    def test_legacy_three_phase_config_migration(self) -> None:
        local_skills = self.proj / ".agents/skills"
        make_skill(local_skills, "plan-edit", "File tree preview")
        make_skill(local_skills, "architect-react-clean", "React clean arch")
        make_skill(local_skills, "git-commit", "Atomic commits")

        legacy_cfg = {
            "skills": [
                {"name": "plan-edit", "source": "kelsonwinith/tool.agent_skills", "phase": "implement"},
                {"name": "architect-react-clean", "source": "kelsonwinith/tool.agent_skills", "phase": "implement"},
                {"name": "git-commit", "source": "kelsonwinith/tool.agent_skills", "phase": "verify"},
            ]
        }
        cfg_path = self.proj / ".agents/workflow.json"
        cfg_path.parent.mkdir(parents=True, exist_ok=True)
        cfg_path.write_text(json.dumps(legacy_cfg), encoding="utf-8")

        skills_out = run_wf(self.proj, self.home, "skills")
        by_name = {s["name"]: s for s in skills_out["skills"]}
        self.assertEqual(by_name["plan-edit"]["stage"], "plan")
        self.assertEqual(by_name["plan-edit"]["kind"], "gate")
        self.assertEqual(by_name["architect-react-clean"]["stage"], "implement")
        self.assertEqual(by_name["architect-react-clean"]["kind"], "rule")
        self.assertEqual(by_name["git-commit"]["stage"], "finalize")
        self.assertEqual(by_name["git-commit"]["kind"], "gate")
        self.assertEqual(by_name["git-commit"]["gateMode"], "preview")

    def test_full_dynamic_pipeline_banners_gates_and_navigation(self) -> None:
        local_skills = self.proj / ".agents/skills"
        make_skill(local_skills, "plan-edit", "File tree preview")
        make_skill(local_skills, "architect-react-clean", "React clean arch")
        make_skill(local_skills, "architect-go-hexagonal", "Go hexagonal arch")
        make_skill(local_skills, "agent-browser", "Browser E2E")
        make_skill(local_skills, "git-commit", "Commit changes")

        run_wf(
            self.proj,
            self.home,
            "bind-skill",
            "--specs",
            "plan-edit",
            "architect-react-clean",
            "architect-go-hexagonal",
            "agent-browser",
            "git-commit",
        )

        # Start task filtering out architect-go-hexagonal as irrelevant
        s0 = run_wf(
            self.proj,
            self.home,
            "start",
            "--mode",
            "Implement",
            "--title",
            "Add Avatar",
            "--active-skills",
            "plan-edit",
            "architect-react-clean",
            "agent-browser",
            "git-commit",
            "--skipped-skills",
            "architect-go-hexagonal",
        )

        # Step 0: Plan [plan-edit] (omits empty Requirements, loads architect-react-clean rule too!)
        self.assertEqual(s0["step"]["id"], "plan:plan-edit")
        self.assertEqual(
            s0["stepBar"],
            "● Plan › ○ Implement › ○ Verify › ○ Finalize",
        )
        used0 = [u["name"] for u in s0["usingSkills"]]
        self.assertEqual(used0, ["architect-react-clean", "plan-edit"])
        self.assertEqual(
            s0["bannerText"],
            "📍 **Phase: Plan** — ● Plan › ○ Implement › ○ Verify › ○ Finalize\n"
            "🧩 **Skills:** `architect-react-clean` (rule), `plan-edit` (gate)",
        )
        self.assertEqual(s0["gate"]["mode"], "skill_preview")
        self.assertEqual(s0["gate"]["questionPrefix"], "[Add Avatar] ● Plan")
        self.assertEqual(s0["gate"]["question"], "[Add Avatar] ● Plan — Approve proposed file tree?")
        self.assertEqual(
            s0["gate"]["options"],
            ["✅ Approve File Tree", "⏩ Skip", "❌ Cancel Task", "🛑 Exit"],
        )
        self.assertNotIn("plan-edit", s0["gate"]["question"])
        for opt in s0["gate"]["options"]:
            self.assertNotIn("plan-edit", opt)
        self.assertNotIn("\ufe0f", json.dumps(s0, ensure_ascii=False))

        # Step 1: Implement core gate points directly to Verify (no skill names in options!)
        s1 = run_wf(self.proj, self.home, "advance")
        self.assertEqual(s1["step"]["id"], "implement")
        self.assertEqual([u["name"] for u in s1["usingSkills"]], ["architect-react-clean"])
        self.assertEqual(s1["gate"]["mode"], "core_gate")
        self.assertEqual(s1["gate"]["questionPrefix"], "[Add Avatar] ● Implement")
        self.assertEqual(
            s1["gate"]["options"],
            ["👉 Next: Verify", "🔁 Refine Requirements", "✅ Done (Skip remaining)", "🛑 Exit"],
        )

        # Step 2: Verify [agent-browser] action gate (no skill names in options!)
        s2 = run_wf(self.proj, self.home, "advance")
        self.assertEqual(s2["step"]["id"], "verify:agent-browser")
        self.assertEqual(s2["gate"]["mode"], "skill_action")
        self.assertEqual(s2["gate"]["questionPrefix"], "[Add Avatar] ● Verify")
        self.assertEqual(s2["gate"]["preOptions"], ["⚡ Run", "⏩ Skip", "🔙 Back to Implement", "🛑 Exit"])
        self.assertEqual(
            s2["gate"]["postOptions"],
            ["👉 Next: Finalize", "🔧 Fix Implementation", "🔁 Refine Requirements", "🔄 Re-run", "🛑 Exit"],
        )

        # Simulate Fix Implementation -> goto implement, then advance back and skip agent-browser
        back_impl = run_wf(self.proj, self.home, "goto", "--step", "implement")
        self.assertEqual(back_impl["step"]["id"], "implement")
        run_wf(self.proj, self.home, "advance")  # back at verify:agent-browser

        # Step 3: Skip Verify -> lands on Finalize (git-commit shown only in 🧩 Skills)
        s3 = run_wf(self.proj, self.home, "advance", "--skip")
        self.assertEqual(s3["step"]["id"], "finalize:git-commit")
        self.assertEqual(
            s3["stepBar"],
            "✓ Plan › ✓ Implement › ✓ Verify › ● Finalize",
        )
        self.assertIn("🧩 **Skills:** `git-commit` (gate)", s3["bannerText"])
        self.assertEqual(s3["gate"]["mode"], "skill_preview")
        self.assertEqual(s3["gate"]["questionPrefix"], "[Add Avatar] ● Finalize")
        self.assertEqual(s3["gate"]["primaryOptions"], ["✅ Approve Commit"])
        self.assertEqual(s3["gate"]["variantOptions"], ["✅ Approve Commits", "🔀 Merge Commits"])
        self.assertEqual(
            s3["gate"]["options"],
            ["✅ Approve Commit", "⏩ Skip", "🔙 Back to Verify", "🛑 Exit"],
        )
        self.assertNotIn("\ufe0f", json.dumps(s3, ensure_ascii=False))

        # Check menu Resume label while paused at finalize:git-commit (stage label only, no skill name)
        paused_menu = run_wf(self.proj, self.home, "menu")
        self.assertEqual(paused_menu["options"][0], "👉 Resume: Add Avatar (Finalize)")

        # Advance past final gate -> completes task and returns menu
        done = run_wf(self.proj, self.home, "advance")
        self.assertTrue(done["completed"])
        self.assertIsNone(done["menu"]["activeTask"])

    def test_multi_gate_stage_and_refactor_skips_requirements(self) -> None:
        local_skills = self.proj / ".agents/skills"
        make_skill(local_skills, "docs-spec", "Spec guardian")
        make_skill(local_skills, "git-commit", "Atomic commits")
        make_skill(local_skills, "create-pr", "Create pull request")

        run_wf(
            self.proj,
            self.home,
            "bind-skill",
            "--specs",
            "docs-spec:requirements:gate:preview:10",
            "git-commit:finalize:gate:preview:10",
            "create-pr:finalize:gate:preview:20",
        )

        # Refactor Code omits docs-spec automatically and sequences git-commit -> create-pr in Finalize
        s0 = run_wf(self.proj, self.home, "start", "--mode", "Refactor Code", "--title", "Clean Auth")
        self.assertEqual(s0["step"]["id"], "plan")
        self.assertIn("docs-spec", s0["skippedSkills"])
        self.assertEqual(s0["stepBar"], "● Plan › ○ Implement › ○ Finalize")

        run_wf(self.proj, self.home, "advance")  # implement
        f1 = run_wf(self.proj, self.home, "advance")  # finalize:git-commit
        self.assertEqual(f1["step"]["id"], "finalize:git-commit")
        self.assertEqual(f1["stepBar"], "✓ Plan › ✓ Implement › ● Finalize")
        self.assertIn("🧩 **Skills:** `git-commit` (gate)", f1["bannerText"])

        f2 = run_wf(self.proj, self.home, "advance")  # finalize:create-pr
        self.assertEqual(f2["step"]["id"], "finalize:create-pr")
        self.assertEqual(f2["stepBar"], "✓ Plan › ✓ Implement › ● Finalize")
        self.assertIn("🧩 **Skills:** `create-pr` (gate)", f2["bannerText"])
        self.assertEqual(f2["gate"]["question"], "[Clean Auth] ● Finalize — Approve finalize?")
        self.assertEqual(f2["gate"]["primaryOptions"], ["✅ Approve"])
        self.assertIn("approve", f2["gate"]["iconPalette"])
        self.assertIn("OVERRIDE `create-pr`'s APPROVAL GATE", f2["gate"]["instruction"])
        self.assertNotIn("\ufe0f", SCRIPT.read_text(encoding="utf-8"))
        self.assertNotIn("\ufe0f", (SCRIPT.parent.parent / "SKILL.md").read_text(encoding="utf-8"))

    def test_implement_dissatisfaction_full_refinement_loops(self) -> None:
        local_skills = self.proj / ".agents/skills"
        make_skill(local_skills, "docs-spec", "Spec guardian")
        make_skill(local_skills, "plan-edit", "File tree preview")
        make_skill(local_skills, "git-commit", "Atomic commits")

        run_wf(
            self.proj,
            self.home,
            "bind-skill",
            "--specs",
            "docs-spec",
            "plan-edit",
            "git-commit",
        )

        # Case A: Implement mode (docs-spec active) -> reach Implement -> dislike result -> loop back to Requirements
        run_wf(self.proj, self.home, "start", "--mode", "Implement", "--title", "Coupon Cap")
        run_wf(self.proj, self.home, "advance")  # -> plan:plan-edit
        impl1 = run_wf(self.proj, self.home, "advance")  # -> implement
        self.assertEqual(impl1["step"]["id"], "implement")
        self.assertEqual(impl1["step"]["iteration"], 1)
        self.assertEqual(
            impl1["gate"]["options"],
            [
                "👉 Next: Finalize",
                "🔁 Refine Requirements",
                "✅ Done (Skip remaining)",
                "🛑 Exit",
            ],
        )
        self.assertNotIn("fixPrompt", impl1["gate"])

        # User clicks "🔁 Refine Requirements" -> goto requirements
        req_loop = run_wf(self.proj, self.home, "goto", "--step", "requirements")
        self.assertEqual(req_loop["step"]["id"], "requirements:docs-spec")
        self.assertEqual(req_loop["step"]["iteration"], 2)
        self.assertEqual(req_loop["activeTask"]["completedSteps"], [])
        self.assertEqual(
            req_loop["stepBar"],
            "● Requirements › ○ Plan › ○ Implement › ○ Finalize",
        )
        self.assertIn("🧩 **Skills:** `docs-spec` (gate)", req_loop["bannerText"])
        self.assertNotIn("reworkPrompt", req_loop["gate"])

        # Continue forward naturally: Requirements -> Plan -> Implement -> satisfied -> Finalize
        plan_loop = run_wf(self.proj, self.home, "advance")
        self.assertEqual(plan_loop["step"]["id"], "plan:plan-edit")

        impl2 = run_wf(self.proj, self.home, "advance")
        self.assertEqual(impl2["step"]["id"], "implement")
        self.assertEqual(impl2["step"]["iteration"], 2)

        fin = run_wf(self.proj, self.home, "advance")
        self.assertEqual(fin["step"]["id"], "finalize:git-commit")
        run_wf(self.proj, self.home, "complete")

        # Case B: Refactor Code initially skips docs-spec, but at Implement user chooses Refine Requirements -> activates docs-spec!
        run_wf(self.proj, self.home, "start", "--mode", "Refactor Code", "--title", "Order Service")
        impl_ref = run_wf(self.proj, self.home, "advance")  # plan -> implement
        self.assertEqual(impl_ref["step"]["id"], "implement")
        self.assertIn("🔁 Refine Requirements", impl_ref["gate"]["options"])

        dyn_req = run_wf(self.proj, self.home, "goto", "--step", "requirements")
        self.assertEqual(dyn_req["step"]["id"], "requirements:docs-spec")
        self.assertIn("docs-spec", [u["name"] for u in dyn_req["usingSkills"]])
        self.assertNotIn("docs-spec", dyn_req["skippedSkills"])
        self.assertEqual(
            dyn_req["stepBar"],
            "● Requirements › ○ Plan › ○ Implement › ○ Finalize",
        )
        self.assertIn("🧩 **Skills:** `docs-spec` (gate)", dyn_req["bannerText"])
        run_wf(self.proj, self.home, "complete")

        # Case C: Zero skills enabled -> core Plan -> core Implement -> Refine Requirements inserts core Requirements!
        for sk in ("docs-spec", "plan-edit", "git-commit"):
            run_wf(self.proj, self.home, "remove-skill", "--name", sk)
        run_wf(self.proj, self.home, "start", "--mode", "Implement", "--title", "Bare Project")
        bare_impl = run_wf(self.proj, self.home, "advance")
        self.assertEqual(bare_impl["step"]["id"], "implement")
        self.assertEqual(
            bare_impl["gate"]["options"],
            [
                "✅ Done",
                "🔁 Refine Requirements",
                "🛑 Exit",
            ],
        )
        bare_req = run_wf(self.proj, self.home, "goto", "--step", "requirements")
        self.assertEqual(bare_req["step"]["id"], "requirements")
        self.assertEqual(bare_req["step"]["kind"], "core_gate")
        self.assertEqual(bare_req["stepBar"], "● Requirements › ○ Plan › ○ Implement")
        self.assertIn("✅ Approve Requirements", bare_req["gate"]["options"])
        self.assertNotIn("\ufe0f", json.dumps(bare_req, ensure_ascii=False))

    def test_every_submenu_includes_go_back_and_exit(self):
        for gate_name in ("task", "confirmAdd", "confirmDiscovery", "settings"):
            gate = run_wf(self.proj, self.home, "gate", gate_name)
            self.assertIn("🔙 Go Back", gate["options"], f"{gate_name} missing Go Back")
            self.assertIn("🛑 Exit", gate["options"], f"{gate_name} missing Exit")
        settings = run_wf(self.proj, self.home, "gate", "settings")
        self.assertTrue(settings["addPrompts"])
        for prompt in settings["addPrompts"]:
            self.assertIn("🔙 Go Back", prompt["options"])
            self.assertIn("🛑 Exit", prompt["options"])


if __name__ == "__main__":
    unittest.main()
