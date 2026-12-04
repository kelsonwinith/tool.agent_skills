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
        make_skill(local_skills, "git-commit", "Atomic commits")
        make_skill(local_skills, "create-pr", "Create GitHub PR")
        make_skill(global_skills, "agent-browser", "Global E2E browser skill")

        # 1. Menu discovers local git-commit & create-pr, excludes workflow & global agent-browser
        menu1 = run_wf(self.proj, self.home, "menu")
        self.assertIn("discoveryGate", menu1)
        disc_names = {d["name"]: d for d in menu1["discoveredSkills"]}
        self.assertEqual(set(disc_names.keys()), {"git-commit", "create-pr"})
        self.assertEqual(disc_names["git-commit"]["suggested"]["stage"], "finalize")
        self.assertEqual(disc_names["git-commit"]["suggested"]["kind"], "gate")
        self.assertIsNone(disc_names["create-pr"]["suggested"])

        # 2. Enable git-commit, ignore create-pr
        run_wf(self.proj, self.home, "bind-skill", "--specs", "git-commit:finalize:gate:preview:10")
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
            "● Plan [plan-edit] › ○ Implement › ○ Verify [agent-browser] › ○ Finalize [git-commit]",
        )
        used0 = [u["name"] for u in s0["usingSkills"]]
        self.assertEqual(used0, ["architect-react-clean", "plan-edit"])
        self.assertIn("`architect-react-clean` (rule), `plan-edit` (gate)", s0["bannerText"])
        self.assertNotIn("Skipped", s0["bannerText"])
        self.assertEqual(s0["gate"]["mode"], "skill_preview")
        self.assertEqual(s0["gate"]["questionPrefix"], "[Add Avatar] ● Plan [plan-edit]")
        self.assertIn("✅ Approve", s0["gate"]["options"])
        self.assertIn("🛑 Exit", s0["gate"]["options"])

        # Step 1: Implement core gate points directly to Verify (agent-browser)
        s1 = run_wf(self.proj, self.home, "advance")
        self.assertEqual(s1["step"]["id"], "implement")
        self.assertEqual([u["name"] for u in s1["usingSkills"]], ["architect-react-clean"])
        self.assertEqual(s1["gate"]["mode"], "core_gate")
        self.assertEqual(s1["gate"]["options"][0], "➡️ Next: Verify (agent-browser)")

        # Step 2: Verify [agent-browser] action gate
        s2 = run_wf(self.proj, self.home, "advance")
        self.assertEqual(s2["step"]["id"], "verify:agent-browser")
        self.assertEqual(s2["gate"]["mode"], "skill_action")
        self.assertEqual(s2["gate"]["preOptions"][0], "▶️ Run agent-browser")
        self.assertEqual(s2["gate"]["postOptions"][0], "➡️ Next: Finalize (git-commit)")

        # Simulate Fix Issues -> goto implement, then advance back and skip agent-browser
        back_impl = run_wf(self.proj, self.home, "goto", "--step", "implement")
        self.assertEqual(back_impl["step"]["id"], "implement")
        run_wf(self.proj, self.home, "advance")  # back at verify:agent-browser

        # Step 3: Skip agent-browser -> lands on Finalize [git-commit]
        s3 = run_wf(self.proj, self.home, "advance", "--skip")
        self.assertEqual(s3["step"]["id"], "finalize:git-commit")
        self.assertEqual(
            s3["stepBar"],
            "✓ Plan [plan-edit] › ✓ Implement › ✓ Verify [agent-browser] › ● Finalize [git-commit]",
        )
        self.assertEqual(s3["gate"]["mode"], "skill_preview")
        self.assertEqual(s3["gate"]["questionPrefix"], "[Add Avatar] ● Finalize [git-commit]")

        # Check menu Resume label while paused at finalize:git-commit
        paused_menu = run_wf(self.proj, self.home, "menu")
        self.assertEqual(paused_menu["options"][0], "👉 Resume: Add Avatar (Finalize (git-commit))")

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
        self.assertEqual(s0["stepBar"], "● Plan › ○ Implement › ○ Finalize [git-commit → create-pr]")

        run_wf(self.proj, self.home, "advance")  # implement
        f1 = run_wf(self.proj, self.home, "advance")  # finalize:git-commit
        self.assertEqual(f1["step"]["id"], "finalize:git-commit")
        self.assertEqual(f1["stepBar"], "✓ Plan › ✓ Implement › ● Finalize [● git-commit → ○ create-pr]")

        f2 = run_wf(self.proj, self.home, "advance")  # finalize:create-pr
        self.assertEqual(f2["step"]["id"], "finalize:create-pr")
        self.assertEqual(f2["stepBar"], "✓ Plan › ✓ Implement › ● Finalize [✓ git-commit → ● create-pr]")


if __name__ == "__main__":
    unittest.main()
