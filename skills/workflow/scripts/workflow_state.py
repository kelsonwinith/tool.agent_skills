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

OWN_SKILLS = [
    {"name": "docs-spec", "source": DEFAULT_REPO, "phase": "requirements"},
    {"name": "architect-react-clean", "source": DEFAULT_REPO, "phase": "implement"},
    {"name": "architect-go-hexagonal", "source": DEFAULT_REPO, "phase": "implement"},
    {"name": "plan-edit", "source": DEFAULT_REPO, "phase": "implement"},
    {"name": "git-commit", "source": DEFAULT_REPO, "phase": "verify"},
]

EXTERNAL_SKILLS = [
    {"name": "vercel-react-best-practices", "source": "vercel-labs/agent-skills", "phase": "implement"},
    {"name": "vercel-composition-patterns", "source": "vercel-labs/agent-skills", "phase": "implement"},
    {"name": "web-design-guidelines", "source": "vercel-labs/agent-skills", "phase": "implement"},
    {"name": "agent-browser", "source": "vercel-labs/agent-browser", "phase": "verify"},
    {"name": "skill-creator", "source": "anthropics/skills", "phase": "implement"},
]

ALL_KNOWN_SKILLS = {s["name"]: s for s in OWN_SKILLS + EXTERNAL_SKILLS}

MAIN_OPTIONS = ["🚀 Implement", "🐛 Fix Bug", "🔁 Refactor Code", "🧰 Settings", "🛑 Exit"]

GATE_MENUS = {
    "task": {"question": "What would you like to work on?", "options": ["🔙 Back", "🛑 Exit"]},
    "gate1": {"question": "Confirm plan?", "options": ["✅ Approve", "🔙 Go Back"]},
    "gate2": {"question": "Confirm implementation plan?", "options": ["✅ Approve", "🔙 Go Back", "❌ Cancel"]},
    "post": {"question": "Implementation complete. What next?", "options": ["✅ Done", "🛑 Exit"]},
    "confirmAdd": {"question": "Confirm skill bindings?", "options": ["✅ Approve", "🔙 Go Back"]},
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
    out = {
        "activeTask": active,
        "question": "What would you like to do?",
        "options": options,
    }
    if active and active.get("phase") in ("gate1", "gate2", "post"):
        out["resumeGate"] = active["phase"]
    return out


def cmd_add_skill(names: list[str], source: str, phase: str | None) -> dict:
    clean_names = [n for n in names if n and "Skip" not in n]
    cfg = read_json(WORKFLOW_CONFIG, {"skills": []})
    existing = {s.get("name"): s for s in cfg.get("skills", [])}
    by_source: dict[str, list[str]] = {}
    for item in clean_names:
        if "=" in item:
            n, item_phase = item.split("=", 1)
        else:
            n, item_phase = item, phase
        rec = ALL_KNOWN_SKILLS.get(n, {})
        src = rec.get("source", source)
        if src != "local" and not resolve_skill_path(n):
            by_source.setdefault(src, []).append(n)
        existing[n] = {
            "name": n,
            "source": src,
            "phase": item_phase or rec.get("phase", "implement"),
        }
    for src, skill_list in by_source.items():
        subprocess.run(["npx", "skills", "add", src, "--skill", *skill_list, "-y"], check=False)
    cfg["skills"] = list(existing.values())
    write_json(WORKFLOW_CONFIG, cfg)
    return cfg


def cmd_remove_skill(name: str) -> dict:
    cfg = read_json(WORKFLOW_CONFIG, {"skills": []})
    cfg["skills"] = [s for s in cfg.get("skills", []) if s.get("name") != name]
    write_json(WORKFLOW_CONFIG, cfg)
    return cfg


STEPS = [
    ("phase1", "Requirements"),
    ("phase2", "Plan"),
    ("phase3", "Execute"),
    ("post", "Verify"),
]

PHASE_TO_STEP = {
    "phase1": 0,
    "gate1": 0,
    "phase2": 1,
    "gate2": 1,
    "phase3": 2,
    "post": 3,
    "verify": 3,
}


def step_bar(phase: str | None) -> str:
    idx = PHASE_TO_STEP.get(phase or "phase1", 0)
    parts = []
    for i, (_, label) in enumerate(STEPS):
        icon = "✓" if i < idx else ("●" if i == idx else "○")
        parts.append(f"{icon} {label}")
    return " › ".join(parts)


def cmd_start(mode: str, title: str, phase: str) -> dict:
    state = {
        "activeTask": {"mode": mode, "title": title, "phase": phase, "stack": None, "requestDoc": None},
        "updatedAt": now_iso(),
    }
    write_json(WORKFLOW_STATE, state)
    return {**state, "stepBar": step_bar(phase)}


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
    return {**state, "stepBar": step_bar(active.get("phase"))}


def cmd_complete() -> dict:
    state = {"activeTask": None, "updatedAt": now_iso()}
    write_json(WORKFLOW_STATE, state)
    return state


def read_description(skill_path: str | None) -> str | None:
    if not skill_path:
        return None
    try:
        for line in Path(skill_path).read_text(encoding="utf-8").splitlines()[:15]:
            if line.startswith("description:"):
                return line.split(":", 1)[1].strip().strip('"').strip("'")
    except OSError:
        pass
    return None


def cmd_skills(phase: str) -> dict:
    cfg = read_json(WORKFLOW_CONFIG, {"skills": []})
    matched = []
    for e in cfg.get("skills", []):
        if e.get("phase") != phase:
            continue
        sp = resolve_skill_path(e.get("name", ""))
        matched.append({
            "name": e.get("name", ""),
            "description": read_description(sp),
            "skillPath": sp,
        })
    return {"phase": phase, "skills": matched}


def cmd_settings() -> dict:
    cfg = read_json(WORKFLOW_CONFIG, {"skills": []})
    overview = {"requirements": [], "implement": [], "verify": []}
    bound = set()
    for entry in cfg.get("skills", []):
        phase = entry.get("phase", "implement")
        name = entry.get("name", "")
        bound.add(name)
        overview.setdefault(phase, []).append({
            "name": name,
            "installed": resolve_skill_path(name) is not None,
        })
    own_avail = [s["name"] for s in OWN_SKILLS if s["name"] not in bound]
    ext_avail = [s["name"] for s in EXTERNAL_SKILLS if s["name"] not in bound]
    add_prompts = []
    if own_avail:
        add_prompts.append({"question": "Add Our Skills?", "options": own_avail + ["⏩ Skip"]})
    if ext_avail:
        add_prompts.append({"question": "Add External Recommended Skills?", "options": ext_avail + ["⏩ Skip"]})
    return {**GATE_MENUS["settings"], "overview": overview, "addPrompts": add_prompts}


def cmd_gate(name: str) -> dict:
    if name == "settings":
        return cmd_settings()
    out = dict(GATE_MENUS[name])
    if name in ("gate1", "gate2", "post"):
        state = read_json(WORKFLOW_STATE, {"activeTask": None})
        title = (state.get("activeTask") or {}).get("title")
        bar = step_bar(name)
        prefix = f"[{title}] {bar}" if title else bar
        out["question"] = f"{prefix} — {out['question']}"
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Workflow state & menu helper")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("menu")
    sub.add_parser("complete")
    sub.add_parser("reset")

    p_add = sub.add_parser("add-skill")
    p_add.add_argument("--names", nargs="+", required=True)
    p_add.add_argument("--source", default=DEFAULT_REPO)
    p_add.add_argument("--phase", choices=["requirements", "implement", "verify"])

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
        "add-skill": lambda: cmd_add_skill(args.names, args.source, args.phase),
        "remove-skill": lambda: cmd_remove_skill(args.name),
        "start": lambda: cmd_start(args.mode, args.title, args.phase),
        "update": lambda: cmd_update(args.phase, args.stack, args.request_doc),
        "complete": cmd_complete,
        "reset": cmd_complete,
        "gate": lambda: cmd_gate(args.name),
        "skills": lambda: cmd_skills(args.phase),
    }
    print(json.dumps(handlers[args.cmd](), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
