#!/usr/bin/env python3
"""State tracker, skill config manager, and menu builder for /workflow."""

import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

WORKFLOW_CONFIG = Path(".agents/workflow.json")
WORKFLOW_STATE = Path(".temp/workflow/state.json")
GITIGNORE = Path(".gitignore")
DEFAULT_REPO = "kelsonwinith/tool.agent_skills"

SKILL_SEARCH_DIRS = [
    Path(".agents/skills"),
    Path(".claude/skills"),
    Path(".cursor/skills"),
    Path(".agent/skills"),
    Path.home() / ".agents/skills",
    Path.home() / ".claude/skills",
]

RECOMMENDED_SKILLS = [
    {"name": "docs-spec", "source": DEFAULT_REPO, "phase": "requirements"},
    {"name": "architect-react-clean", "source": DEFAULT_REPO, "phase": "implement"},
    {"name": "architect-go-hexagonal", "source": DEFAULT_REPO, "phase": "implement"},
    {"name": "plan-edit", "source": DEFAULT_REPO, "phase": "implement"},
    {"name": "git-commit", "source": DEFAULT_REPO, "phase": "verify"},
]

MAIN_OPTIONS = ["🚀 Implement", "🐛 Fix Bug", "🔁 Refactor Code", "🧰 Settings", "🛑 Exit"]

GATE_MENUS = {
    "task": {"question": "What would you like to work on?", "options": ["🔙 Back", "🛑 Exit"]},
    "gate1": {"question": "Confirm plan?", "options": ["✅ Approve", "📝 Revise", "🔙 Go Back"]},
    "gate2": {"question": "Confirm implementation plan?", "options": ["✅ Approve", "📝 Revise", "🔙 Go Back", "❌ Cancel"]},
    "post": {"question": "Implementation complete. What next?", "options": ["✅ Done", "📝 Revise", "🛑 Exit"]},
    "settings": {"question": "Workflow Settings", "options": ["➕ Add Skill", "➖ Remove Skill", "🔄 Update Skills", "🔙 Go Back"]},
}


def read_json(path: Path, default: dict) -> dict:
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
    return default


def ensure_gitignore() -> None:
    lines = GITIGNORE.read_text(encoding="utf-8").splitlines() if GITIGNORE.exists() else []
    if not any(line.strip() in (".temp", ".temp/") for line in lines):
        with GITIGNORE.open("a", encoding="utf-8") as f:
            if lines and lines[-1] != "":
                f.write("\n")
            f.write(".temp/\n")


def write_json(path: Path, data: dict) -> None:
    if path == WORKFLOW_STATE:
        ensure_gitignore()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def resolve_skill_path(name: str) -> str | None:
    for base in SKILL_SEARCH_DIRS:
        candidate = base / name / "SKILL.md"
        if candidate.exists():
            return str(candidate)
    return None


def cmd_menu() -> dict:
    state = read_json(WORKFLOW_STATE, {"activeTask": None, "updatedAt": None})
    active = state.get("activeTask")
    options = list(MAIN_OPTIONS)
    if active:
        phase = active.get("phase", "phase1")
        label = f"👉 Resume: {active.get('title', 'Task')} ({phase})"
        options = [label, "🧹 Discard Task"] + options
    needs_setup = not WORKFLOW_CONFIG.exists()
    out = {
        "needsSetup": needs_setup,
        "activeTask": active,
        "question": "What would you like to do?",
        "options": options,
    }
    if active and active.get("phase") in ("gate1", "gate2", "post"):
        out["resumeGate"] = active["phase"]
    if needs_setup:
        out["setupPrompt"] = {
            "question": "Install recommended skills?",
            "options": [s["name"] for s in RECOMMENDED_SKILLS] + ["⏩ Skip"],
        }
    return out


def cmd_setup(names: list[str]) -> dict:
    by_name = {s["name"]: s for s in RECOMMENDED_SKILLS}
    selected = [by_name[n] for n in names if n in by_name]
    to_install = [s for s in selected if not resolve_skill_path(s["name"])]
    if to_install:
        skill_args = [s["name"] for s in to_install]
        subprocess.run(
            ["npx", "skills", "add", DEFAULT_REPO, "--skill", *skill_args, "-y"],
            check=False,
        )
    cfg = {"skills": selected}
    write_json(WORKFLOW_CONFIG, cfg)
    return cfg


def cmd_add_skill(name: str, source: str, phase: str) -> dict:
    if source != "local" and not resolve_skill_path(name):
        subprocess.run(["npx", "skills", "add", source, "--skill", name, "-y"], check=False)
    cfg = read_json(WORKFLOW_CONFIG, {"skills": []})
    skills = [s for s in cfg.get("skills", []) if s.get("name") != name]
    skills.append({"name": name, "source": source, "phase": phase})
    cfg["skills"] = skills
    write_json(WORKFLOW_CONFIG, cfg)
    return cfg


def cmd_remove_skill(name: str) -> dict:
    cfg = read_json(WORKFLOW_CONFIG, {"skills": []})
    cfg["skills"] = [s for s in cfg.get("skills", []) if s.get("name") != name]
    write_json(WORKFLOW_CONFIG, cfg)
    return cfg


def cmd_start(mode: str, title: str, phase: str) -> dict:
    state = {
        "activeTask": {"mode": mode, "title": title, "phase": phase, "stack": None, "requestDoc": None},
        "updatedAt": now_iso(),
    }
    write_json(WORKFLOW_STATE, state)
    return state


def cmd_update(phase: str | None, stack: str | None, request_doc: str | None) -> dict:
    state = read_json(WORKFLOW_STATE, {"activeTask": None, "updatedAt": None})
    active = state.get("activeTask") or {}
    if phase is not None:
        active["phase"] = phase
    if stack is not None:
        active["stack"] = stack
    if request_doc is not None:
        active["requestDoc"] = request_doc
    state["activeTask"] = active
    state["updatedAt"] = now_iso()
    write_json(WORKFLOW_STATE, state)
    return state


def cmd_complete() -> dict:
    state = {"activeTask": None, "updatedAt": now_iso()}
    write_json(WORKFLOW_STATE, state)
    return state


def cmd_skills(phase: str) -> dict:
    cfg = read_json(WORKFLOW_CONFIG, {"skills": []})
    matched = [
        {"name": e.get("name", ""), "skillPath": resolve_skill_path(e.get("name", ""))}
        for e in cfg.get("skills", [])
        if e.get("phase") == phase
    ]
    return {"phase": phase, "skills": matched}


def main() -> None:
    parser = argparse.ArgumentParser(description="Workflow state & menu helper")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("menu")
    sub.add_parser("complete")
    sub.add_parser("reset")

    p_setup = sub.add_parser("setup")
    p_setup.add_argument("--skills", nargs="*", default=[])

    p_add = sub.add_parser("add-skill")
    p_add.add_argument("--name", required=True)
    p_add.add_argument("--source", default=DEFAULT_REPO)
    p_add.add_argument("--phase", required=True, choices=["requirements", "implement", "verify"])

    p_rm = sub.add_parser("remove-skill")
    p_rm.add_argument("--name", required=True)

    p_start = sub.add_parser("start")
    p_start.add_argument("--mode", required=True)
    p_start.add_argument("--title", required=True)
    p_start.add_argument("--phase", default="phase1")

    p_update = sub.add_parser("update")
    p_update.add_argument("--phase")
    p_update.add_argument("--stack")
    p_update.add_argument("--request-doc")

    p_gate = sub.add_parser("gate")
    p_gate.add_argument("name", choices=list(GATE_MENUS.keys()))

    p_skills = sub.add_parser("skills")
    p_skills.add_argument("--phase", required=True)

    args = parser.parse_args()
    handlers = {
        "menu": cmd_menu,
        "setup": lambda: cmd_setup(args.skills),
        "add-skill": lambda: cmd_add_skill(args.name, args.source, args.phase),
        "remove-skill": lambda: cmd_remove_skill(args.name),
        "start": lambda: cmd_start(args.mode, args.title, args.phase),
        "update": lambda: cmd_update(args.phase, args.stack, args.request_doc),
        "complete": cmd_complete,
        "reset": cmd_complete,
        "gate": lambda: GATE_MENUS[args.name],
        "skills": lambda: cmd_skills(args.phase),
    }
    print(json.dumps(handlers[args.cmd](), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
