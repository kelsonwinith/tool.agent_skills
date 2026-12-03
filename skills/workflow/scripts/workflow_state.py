#!/usr/bin/env python3
"""Lightweight state tracker and menu builder for /workflow."""

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path

WORKFLOW_CONFIG = Path(".agents/workflow.json")
WORKFLOW_STATE = Path(".temp/workflow/state.json")
GITIGNORE = Path(".gitignore")

SKILL_SEARCH_DIRS = [
    Path(".agents/skills"),
    Path(".claude/skills"),
    Path(".cursor/skills"),
    Path(".agent/skills"),
    Path.home() / ".agents/skills",
    Path.home() / ".claude/skills",
]

MAIN_OPTIONS = [
    "New Feature",
    "Fix Bug",
    "Change Requirements",
    "Refactor Code",
    "Remove Feature",
    "Setup / Chore",
    "Settings",
    "Exit",
]

GATE_MENUS = {
    "gate1": {
        "question": "Confirm plan?",
        "options": ["Approve", "Revise", "Go Back"],
    },
    "gate2": {
        "question": "Confirm implementation plan?",
        "options": ["Approve", "Revise", "Go Back", "Cancel"],
    },
    "setup": {
        "question": "What setup / chore?",
        "options": [
            "Git / Repo Setup",
            "Docker / Compose",
            "CI / CD Pipeline",
            "Dependencies / Env",
            "Go Back",
        ],
    },
    "settings": {
        "question": "Workflow Settings",
        "options": ["Add Skill", "Remove Skill", "Update Skills", "Go Back"],
    },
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
        label = f"Resume: {active.get('title', 'Task')} ({active.get('phase', 'in-progress')})"
        options = [label, "Discard Task"] + options
    return {
        "needsSetup": not WORKFLOW_CONFIG.exists(),
        "activeTask": active,
        "question": "What would you like to do?",
        "options": options,
    }


def cmd_start(mode: str, title: str, phase: str) -> dict:
    state = {
        "activeTask": {
            "mode": mode,
            "title": title,
            "phase": phase,
            "stack": None,
            "requestDoc": None,
        },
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
    matched = []
    for entry in cfg.get("skills", []):
        if entry.get("phase") != phase:
            continue
        name = entry.get("name", "")
        matched.append({
            "name": name,
            "skillPath": resolve_skill_path(name),
        })
    return {"phase": phase, "skills": matched}


def main() -> None:
    parser = argparse.ArgumentParser(description="Workflow state & menu helper")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("menu")
    sub.add_parser("complete")
    sub.add_parser("reset")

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

    if args.cmd == "menu":
        out = cmd_menu()
    elif args.cmd == "start":
        out = cmd_start(args.mode, args.title, args.phase)
    elif args.cmd == "update":
        out = cmd_update(args.phase, args.stack, args.request_doc)
    elif args.cmd in ("complete", "reset"):
        out = cmd_complete()
    elif args.cmd == "gate":
        out = GATE_MENUS[args.name]
    elif args.cmd == "skills":
        out = cmd_skills(args.phase)
    else:
        out = {}

    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
