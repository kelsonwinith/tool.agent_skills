#!/usr/bin/env python3
"""State tracker, skill discovery/binding manager, and dynamic pipeline builder for /workflow."""

import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

WORKFLOW_CONFIG = Path(".agents/workflow.json")
WORKFLOW_STATE = Path(".temp/workflow/state.json")
GITIGNORE = Path(".gitignore")
DEFAULT_REPO = "kelsonwinith/tool.agent_skills"

STAGES = ["requirements", "plan", "implement", "verify", "finalize"]
STAGE_LABELS = {
    "requirements": "Requirements",
    "plan": "Plan",
    "implement": "Implement",
    "verify": "Verify",
    "finalize": "Finalize",
}
KINDS = ("gate", "rule")
GATE_MODES = ("preview", "action")

LOCAL_SKILL_DIRS = [
    Path(".agents/skills"),
    Path(".claude/skills"),
    Path(".cursor/skills"),
    Path(".agent/skills"),
]

GLOBAL_SKILL_DIRS = [
    Path.home() / ".agents/skills",
    Path.home() / ".claude/skills",
]

SKILL_SEARCH_DIRS = LOCAL_SKILL_DIRS + GLOBAL_SKILL_DIRS
EXCLUDED_DISCOVERY_NAMES = {"workflow"}

OWN_SKILLS = [
    {"name": "docs-spec", "source": DEFAULT_REPO, "stage": "requirements", "kind": "gate", "gateMode": "preview", "order": 10},
    {"name": "plan-edit", "source": DEFAULT_REPO, "stage": "plan", "kind": "gate", "gateMode": "preview", "order": 10},
    {"name": "code-clean", "source": DEFAULT_REPO, "stage": "implement", "kind": "rule", "gateMode": None, "order": 10},
    {"name": "code-typesafe", "source": DEFAULT_REPO, "stage": "implement", "kind": "rule", "gateMode": None, "order": 10},
    {"name": "architect-react-clean", "source": DEFAULT_REPO, "stage": "implement", "kind": "rule", "gateMode": None, "order": 10},
    {"name": "architect-go-hexagonal", "source": DEFAULT_REPO, "stage": "implement", "kind": "rule", "gateMode": None, "order": 10},
    {"name": "git-commit", "source": DEFAULT_REPO, "stage": "finalize", "kind": "gate", "gateMode": "preview", "order": 10},
]

EXTERNAL_SKILLS = [
    {"name": "vercel-react-best-practices", "source": "vercel-labs/agent-skills", "stage": "implement", "kind": "rule", "gateMode": None, "order": 20},
    {"name": "vercel-composition-patterns", "source": "vercel-labs/agent-skills", "stage": "implement", "kind": "rule", "gateMode": None, "order": 20},
    {"name": "web-design-guidelines", "source": "vercel-labs/agent-skills", "stage": "implement", "kind": "rule", "gateMode": None, "order": 30},
    {"name": "agent-browser", "source": "vercel-labs/agent-browser", "stage": "verify", "kind": "gate", "gateMode": "action", "order": 10},
    {"name": "skill-creator", "source": "anthropics/skills", "stage": "implement", "kind": "rule", "gateMode": None, "order": 40},
]

ALL_KNOWN_SKILLS = {s["name"]: s for s in OWN_SKILLS + EXTERNAL_SKILLS}

SKILL_PREVIEW_PRESETS = {
    "docs-spec": {
        "prompt": "Approve specification alignment?",
        "primaryOptions": ["✅ Approve Spec"],
        "variantOptions": [],
    },
    "plan-edit": {
        "prompt": "Approve proposed file tree?",
        "primaryOptions": ["✅ Approve File Tree"],
        "variantOptions": [],
    },
    "git-commit": {
        "prompt": "Approve planned commit(s)?",
        "primaryOptions": ["✅ Approve Commit"],
        "variantOptions": ["✅ Approve Commits", "🔀 Merge Commits"],
    },
}

GATE_ICON_PALETTE = {
    "approve": "✅",
    "merge": "🔀",
    "ship": "🚀",
    "draft": "📝",
    "package": "📦",
    "run": "⚡",
    "inspect": "🔍",
}

MAIN_OPTIONS = ["🚀 Implement", "🐛 Fix Bug", "🔁 Refactor Code", "🧰 Settings", "🛑 Exit"]

STATIC_GATES = {
    "task": {"question": "What would you like to work on?", "options": ["🔙 Go Back", "🛑 Exit"]},
    "confirmAdd": {"question": "Confirm skill bindings?", "options": ["✅ Approve", "🔙 Go Back", "🛑 Exit"]},
    "confirmDiscovery": {
        "question": "New project skill(s) detected. Enable in /workflow?",
        "options": ["✅ Enable Suggested", "⏩ Ignore New Skills", "🔙 Go Back", "🛑 Exit"],
    },
    "settings": {
        "question": "Workflow Settings",
        "options": [
            "➕ Add / Enable Skill",
            "🔧 Configure Skill",
            "➖ Remove / Disable Skill",
            "🔄 Update Skills",
            "🔙 Go Back",
            "🛑 Exit",
        ],
    },
}


def read_json(path: Path, default: dict) -> dict:
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
    return json.loads(json.dumps(default))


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
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def resolve_skill_path(name: str, dirs: list[Path] | None = None) -> str | None:
    for base in (dirs if dirs is not None else SKILL_SEARCH_DIRS):
        candidate = base / name / "SKILL.md"
        if candidate.exists():
            return str(candidate)
    return None


def scan_installed_skills(dirs: list[Path]) -> dict[str, str]:
    found: dict[str, str] = {}
    for base in dirs:
        if not base.is_dir():
            continue
        try:
            children = sorted(base.iterdir(), key=lambda p: p.name)
        except OSError:
            continue
        for child in children:
            if child.name.startswith(".") or child.name in EXCLUDED_DISCOVERY_NAMES:
                continue
            skill_md = child / "SKILL.md"
            if skill_md.is_file() and child.name not in found:
                found[child.name] = str(skill_md)
    return found


def read_description(skill_path: str | None) -> str | None:
    if not skill_path:
        return None
    try:
        lines = Path(skill_path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    if not lines or lines[0].strip() != "---":
        return None
    end_idx = None
    for idx in range(1, min(len(lines), 40)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    header = lines[1:end_idx] if end_idx is not None else lines[1:20]
    for i, line in enumerate(header):
        if line.startswith("description:"):
            val = line.split(":", 1)[1].strip()
            if val in (">", "|", ">-", "|-"):
                folded = []
                for sub in header[i + 1 :]:
                    if sub.startswith("  ") or sub.startswith("\t"):
                        folded.append(sub.strip())
                    else:
                        break
                return " ".join(folded).strip() or None
            return val.strip('"').strip("'") or None
    return None


def default_gate_mode(stage: str, kind: str) -> str | None:
    if kind != "gate":
        return None
    return "action" if stage == "verify" else "preview"


def normalize_entry(raw: dict) -> tuple[dict, bool]:
    """Normalize a skill config entry; returns (entry, was_migrated_or_unclassified)."""
    name = raw.get("name", "").strip()
    known = ALL_KNOWN_SKILLS.get(name, {})
    had_stage = "stage" in raw and raw.get("stage") in STAGES
    had_kind = "kind" in raw and raw.get("kind") in KINDS

    if had_stage:
        stage = raw["stage"]
    elif known:
        stage = known["stage"]
    else:
        legacy_phase = raw.get("phase", "implement")
        stage = legacy_phase if legacy_phase in STAGES else "implement"

    if had_kind:
        kind = raw["kind"]
    elif known:
        kind = known["kind"]
    else:
        kind = "gate" if stage in ("requirements", "plan", "verify", "finalize") else "rule"

    gate_mode = raw.get("gateMode") if raw.get("gateMode") in GATE_MODES else known.get("gateMode")
    if kind == "gate" and not gate_mode:
        gate_mode = default_gate_mode(stage, kind)
    elif kind != "gate":
        gate_mode = None

    order = raw.get("order")
    if not isinstance(order, int):
        order = known.get("order", 50)

    enabled = raw.get("enabled", True)
    if not isinstance(enabled, bool):
        enabled = True

    entry = {
        "name": name,
        "source": raw.get("source") or known.get("source") or ("local" if resolve_skill_path(name) else DEFAULT_REPO),
        "stage": stage,
        "kind": kind,
        "gateMode": gate_mode,
        "order": order,
        "enabled": enabled,
    }
    unclassified = (not had_kind) and (not known)
    if raw.get("needsClassification") is True:
        unclassified = True
    if unclassified:
        entry["needsClassification"] = True
    changed = (entry != raw)
    return entry, changed


def load_config(persist_migration: bool = True) -> dict:
    exists = WORKFLOW_CONFIG.exists()
    raw_cfg = read_json(WORKFLOW_CONFIG, {"skills": []})
    normalized = []
    changed = False
    seen = set()
    for item in raw_cfg.get("skills", []):
        name = item.get("name", "").strip()
        if not name or name in seen:
            changed = True
            continue
        seen.add(name)
        norm, item_changed = normalize_entry(item)
        normalized.append(norm)
        if item_changed:
            changed = True
    cfg = {"skills": normalized}
    if exists and changed and persist_migration:
        write_json(WORKFLOW_CONFIG, cfg)
    return cfg


def discover_unbound_local_skills(cfg: dict) -> list[dict]:
    known_names = {s["name"] for s in cfg.get("skills", [])}
    local_installed = scan_installed_skills(LOCAL_SKILL_DIRS)
    discovered = []
    for name, sp in local_installed.items():
        if name in known_names:
            continue
        preset = ALL_KNOWN_SKILLS.get(name)
        suggested = (
            {
                "stage": preset["stage"],
                "kind": preset["kind"],
                "gateMode": preset["gateMode"],
                "order": preset["order"],
            }
            if preset
            else None
        )
        discovered.append({
            "name": name,
            "skillPath": sp,
            "description": read_description(sp),
            "suggested": suggested,
        })
    return discovered


def parse_skill_spec(spec: str, fallback_stage: str | None, fallback_kind: str | None) -> dict:
    """Parse `<name>`, `<name>=<stage>`, or `<name>:<stage>[:<kind>[:<gateMode>[:<order>]]]`."""
    if "=" in spec and ":" not in spec:
        name, stg = spec.split("=", 1)
        parts = [name, stg]
    else:
        parts = spec.split(":")
    name = parts[0].strip()
    for suffix in (" (local)", " (global)"):
        if name.endswith(suffix):
            name = name[: -len(suffix)].strip()
    known = ALL_KNOWN_SKILLS.get(name, {})

    stage = (parts[1].strip() if len(parts) > 1 and parts[1].strip() else None) or fallback_stage or known.get("stage", "implement")
    if stage not in STAGES:
        stage = "implement"

    kind = (parts[2].strip() if len(parts) > 2 and parts[2].strip() else None) or fallback_kind or known.get("kind")
    if kind not in KINDS:
        kind = "gate" if stage in ("requirements", "plan", "verify", "finalize") else "rule"

    gate_mode = parts[3].strip() if len(parts) > 3 and parts[3].strip() in GATE_MODES else known.get("gateMode")
    if kind == "gate" and not gate_mode:
        gate_mode = default_gate_mode(stage, kind)
    elif kind != "gate":
        gate_mode = None

    order = known.get("order", 50)
    if len(parts) > 4 and parts[4].strip():
        try:
            order = int(parts[4].strip())
        except ValueError:
            pass

    return {
        "name": name,
        "stage": stage,
        "kind": kind,
        "gateMode": gate_mode,
        "order": order,
    }


def cmd_bind_skill(
    specs: list[str],
    source: str | None,
    stage: str | None,
    kind: str | None,
    enabled: bool = True,
) -> dict:
    clean_specs = [s for s in specs if s and "Skip" not in s]
    cfg = load_config(persist_migration=False)
    existing = {s["name"]: s for s in cfg.get("skills", [])}
    by_source: dict[str, list[str]] = {}

    for item in clean_specs:
        parsed = parse_skill_spec(item, stage, kind)
        name = parsed["name"]
        if not name or name in EXCLUDED_DISCOVERY_NAMES:
            continue
        prev = existing.get(name, {})
        known = ALL_KNOWN_SKILLS.get(name, {})
        local_or_global_path = resolve_skill_path(name)
        src = (
            source
            or prev.get("source")
            or known.get("source")
            or ("local" if local_or_global_path else DEFAULT_REPO)
        )
        if enabled and src != "local" and not local_or_global_path:
            by_source.setdefault(src, []).append(name)
        existing[name] = {
            "name": name,
            "source": src,
            "stage": parsed["stage"],
            "kind": parsed["kind"],
            "gateMode": parsed["gateMode"],
            "order": parsed["order"],
            "enabled": enabled,
        }

    for src, skill_list in by_source.items():
        subprocess.run(["npx", "skills", "add", src, "--skill", *skill_list, "-y"], check=False)

    cfg["skills"] = list(existing.values())
    write_json(WORKFLOW_CONFIG, cfg)
    return cfg


def cmd_remove_skill(name: str, uninstall: bool = False) -> dict:
    cfg = load_config(persist_migration=False)
    if uninstall:
        subprocess.run(["npx", "skills", "remove", name], check=False)
    on_local_disk = resolve_skill_path(name, LOCAL_SKILL_DIRS) is not None
    updated = []
    for s in cfg.get("skills", []):
        if s.get("name") != name:
            updated.append(s)
        elif on_local_disk and not uninstall:
            # Keep as disabled so auto-discovery does not re-prompt for a still-installed local skill.
            disabled_copy = dict(s)
            disabled_copy["enabled"] = False
            disabled_copy.pop("needsClassification", None)
            updated.append(disabled_copy)
    cfg["skills"] = updated
    write_json(WORKFLOW_CONFIG, cfg)
    return cfg


def enabled_installed_skills(cfg: dict) -> list[dict]:
    items = []
    for entry in cfg.get("skills", []):
        if not entry.get("enabled", True):
            continue
        sp = resolve_skill_path(entry["name"])
        if not sp:
            continue
        items.append({
            **entry,
            "installed": True,
            "skillPath": sp,
            "description": read_description(sp),
        })
    items.sort(key=lambda x: (STAGES.index(x["stage"]), x.get("order", 50), x["name"]))
    return items


def cmd_skills(stage: str | None) -> dict:
    cfg = load_config()
    all_skills = enabled_installed_skills(cfg)
    if stage is None:
        grouped = {st: [] for st in STAGES}
        for s in all_skills:
            grouped[s["stage"]].append(s)
        return {"stages": grouped, "skills": all_skills}

    # Legacy alias mapping
    stage_norm = "finalize" if stage == "post" else stage
    matched = [s for s in all_skills if s["stage"] == stage_norm]
    extra_rules = []
    if stage_norm == "plan":
        extra_rules = [s for s in all_skills if s["stage"] == "implement" and s["kind"] == "rule"]
    return {"stage": stage_norm, "skills": matched, "inheritedRuleSkills": extra_rules}


def build_pipeline(mode: str, active_skills: list[dict]) -> list[dict]:
    by_stage: dict[str, list[dict]] = {st: [] for st in STAGES}
    for s in active_skills:
        by_stage[s["stage"]].append(s)
    for st in STAGES:
        by_stage[st].sort(key=lambda x: (x.get("order", 50), x["name"]))

    pipeline: list[dict] = []

    # 1. Requirements (dynamic: skipped for Refactor Code unless explicitly passed in active_skills, and skipped if empty)
    req_skills = by_stage["requirements"]
    if req_skills and mode != "Refactor Code":
        req_gates = [s for s in req_skills if s["kind"] == "gate"]
        if req_gates:
            for g in req_gates:
                pipeline.append({
                    "id": f"requirements:{g['name']}",
                    "stage": "requirements",
                    "kind": "skill_gate",
                    "skill": g["name"],
                    "gateMode": g.get("gateMode") or "preview",
                })
        else:
            pipeline.append({
                "id": "requirements",
                "stage": "requirements",
                "kind": "core_gate",
                "skill": None,
                "gateMode": None,
            })

    # 2. Plan (core stage: always included; uses skill_gate if a plan gate skill like plan-edit is active)
    plan_gates = [s for s in by_stage["plan"] if s["kind"] == "gate"]
    if plan_gates:
        for g in plan_gates:
            pipeline.append({
                "id": f"plan:{g['name']}",
                "stage": "plan",
                "kind": "skill_gate",
                "skill": g["name"],
                "gateMode": g.get("gateMode") or "preview",
            })
    else:
        pipeline.append({
            "id": "plan",
            "stage": "plan",
            "kind": "core_gate",
            "skill": None,
            "gateMode": None,
        })

    # 3. Implement (core stage: always included; executes code changes with implement rule skills, then confirms)
    pipeline.append({
        "id": "implement",
        "stage": "implement",
        "kind": "core_gate",
        "skill": None,
        "gateMode": None,
    })

    # 4. Verify & 5. Finalize (dynamic sequential gates when skills exist)
    for dyn_stage in ("verify", "finalize"):
        st_skills = by_stage[dyn_stage]
        if not st_skills:
            continue
        st_gates = [s for s in st_skills if s["kind"] == "gate"]
        if st_gates:
            for g in st_gates:
                pipeline.append({
                    "id": f"{dyn_stage}:{g['name']}",
                    "stage": dyn_stage,
                    "kind": "skill_gate",
                    "skill": g["name"],
                    "gateMode": g.get("gateMode") or default_gate_mode(dyn_stage, "gate"),
                })
        else:
            pipeline.append({
                "id": dyn_stage,
                "stage": dyn_stage,
                "kind": "core_gate",
                "skill": None,
                "gateMode": None,
            })

    return pipeline


def render_step_bar(pipeline: list[dict], cursor: int) -> str:
    if not pipeline:
        return ""
    grouped: list[tuple[str, list[int]]] = []
    for idx, node in enumerate(pipeline):
        st = node["stage"]
        if not grouped or grouped[-1][0] != st:
            grouped.append((st, [idx]))
        else:
            grouped[-1][1].append(idx)

    parts = []
    for st, indices in grouped:
        if all(i < cursor for i in indices):
            icon = "✓"
        elif any(i == cursor for i in indices):
            icon = "●"
        else:
            icon = "○"
        label = STAGE_LABELS.get(st, st.capitalize())
        parts.append(f"{icon} {label}")
    return " › ".join(parts)


def step_short_label(node: dict) -> str:
    return STAGE_LABELS.get(node["stage"], node["stage"].capitalize())


def skills_for_step(node: dict, active_skills: list[dict]) -> list[dict]:
    st = node["stage"]
    used: list[dict] = []
    # Include rule skills for this stage (and implement rules during plan)
    for s in active_skills:
        if s["kind"] == "rule" and (s["stage"] == st or (st == "plan" and s["stage"] == "implement")):
            used.append(s)
    # Include the specific gate skill if this is a skill_gate, or any stage skills for core_gate
    if node.get("skill"):
        for s in active_skills:
            if s["name"] == node["skill"] and s not in used:
                used.append(s)
    else:
        for s in active_skills:
            if s["stage"] == st and s not in used:
                used.append(s)
    return used


def build_step_payload(state: dict) -> dict:
    active = state.get("activeTask")
    if not active:
        return {"activeTask": None}

    cfg = load_config()
    installed_map = {s["name"]: s for s in enabled_installed_skills(cfg)}
    active_names = active.get("activeSkills")
    if active_names is None:
        active_skill_objs = list(installed_map.values())
    else:
        active_skill_objs = [installed_map[n] for n in active_names if n in installed_map]

    pipeline = active.get("pipeline") or build_pipeline(active.get("mode", "Implement"), active_skill_objs)
    cursor = max(0, min(active.get("cursor", 0), len(pipeline) - 1))
    iteration = active.get("iteration", 1)
    node = pipeline[cursor]
    next_node = pipeline[cursor + 1] if cursor + 1 < len(pipeline) else None
    prev_node = pipeline[cursor - 1] if cursor > 0 else None

    bar = render_step_bar(pipeline, cursor)
    using = skills_for_step(node, active_skill_objs)
    skipped = active.get("skippedSkills") or []
    stage_label = STAGE_LABELS.get(node["stage"], node["stage"].capitalize())

    if using:
        skills_str = ", ".join(f"`{s['name']}` ({s['kind']})" for s in using)
    else:
        skills_str = "_none (core workflow)_"
    banner_text = f"📍 **Phase: {stage_label}** — {bar}\n🧩 **Skills:** {skills_str}"

    title = active.get("title")
    prefix_core = f"● {stage_label}"
    q_prefix = f"[{title}] {prefix_core}" if title else prefix_core

    back_opt = f"🔙 Back to {step_short_label(prev_node)}" if prev_node else "❌ Cancel Task"
    next_opt = f"👉 Next: {step_short_label(next_node)}" if next_node else "✅ Done"

    if node["kind"] == "core_gate":
        if node["stage"] == "implement":
            if next_node:
                question = f"{q_prefix} — Implementation complete. Continue to {step_short_label(next_node)}?"
                options = [next_opt, "🔁 Refine Requirements", "✅ Done (Skip remaining)", "🛑 Exit"]
            else:
                question = f"{q_prefix} — Implementation complete. Finish task?"
                options = ["✅ Done", "🔁 Refine Requirements", "🛑 Exit"]
            gate = {
                "mode": "core_gate",
                "questionPrefix": q_prefix,
                "question": question,
                "options": options,
            }
        elif node["stage"] == "plan":
            question = f"{q_prefix} — Confirm implementation plan?"
            options = ["✅ Approve Plan", back_opt, "🛑 Exit"] if prev_node else ["✅ Approve Plan", "❌ Cancel Task", "🛑 Exit"]
            gate = {
                "mode": "core_gate",
                "questionPrefix": q_prefix,
                "question": question,
                "options": options,
            }
        elif node["stage"] == "requirements":
            prompt_text = "Approve refined requirements?" if iteration > 1 else "Approve requirements?"
            question = f"{q_prefix} — {prompt_text}"
            options = ["✅ Approve Requirements", back_opt, "🛑 Exit"]
            gate = {
                "mode": "core_gate",
                "questionPrefix": q_prefix,
                "question": question,
                "options": options,
            }
        else:
            question = f"{q_prefix} — Confirm {stage_label.lower()}?"
            options = [next_opt if node["stage"] in ("verify", "finalize") else "✅ Approve", back_opt, "🛑 Exit"]
            gate = {
                "mode": "core_gate",
                "questionPrefix": q_prefix,
                "question": question,
                "options": options,
            }
    elif node.get("gateMode") == "action":
        gate = {
            "mode": "skill_action",
            "questionPrefix": q_prefix,
            "preQuestion": f"{q_prefix} — Run {stage_label.lower()}?",
            "preOptions": ["⚡ Run", "⏩ Skip", back_opt, "🛑 Exit"],
            "postQuestion": f"{q_prefix} — {stage_label} finished. What next?",
            "postOptions": [
                next_opt,
                "🔧 Fix Implementation",
                "🔁 Refine Requirements",
                "🔄 Re-run",
                "🛑 Exit",
            ],
        }
    else:
        sk = node["skill"]
        preset = SKILL_PREVIEW_PRESETS.get(sk, {})
        prompt_suffix = preset.get("prompt", f"Approve {stage_label.lower()}?")
        primary_opts = list(preset.get("primaryOptions", ["✅ Approve"]))
        variant_opts = list(preset.get("variantOptions", []))
        control_opts = ["⏩ Skip", back_opt, "🛑 Exit"]
        gate = {
            "mode": "skill_preview",
            "questionPrefix": q_prefix,
            "question": f"{q_prefix} — {prompt_suffix}",
            "primaryOptions": primary_opts,
            "variantOptions": variant_opts,
            "options": [*primary_opts, *control_opts],
            "controlOptions": control_opts,
            "iconPalette": GATE_ICON_PALETTE,
            "instruction": (
                f"Read `{sk}` SKILL.md and follow its instructions up to its confirmation point (create/update any "
                f"stage-owned files or artifacts it specifies; hold off only on its post-confirmation action and never "
                f"edit application source code before `implement`). OVERRIDE `{sk}`'s APPROVAL GATE: never invoke `{sk}`'s "
                f"raw ask_question / plain-text confirmation directly, never pass bare icon-less option labels, and "
                f"do NOT put `{sk}`'s skill name in the question title or option labels (skill names belong only in "
                f"`bannerText`'s `🧩 Skills:` line). Call ask_question once using `{q_prefix} — <concise approval prompt>` "
                f"(or `gate.question`) and prettified icon-prefixed primary choices (use `gate.primaryOptions` / "
                f"`gate.variantOptions`, or map 1-2 execution actions from `{sk}` with leading icons from "
                f"`gate.iconPalette`, stripping redundant Edit/Revise/Cancel options and avoiding U+FE0F variation-selector "
                f"emojis) followed by `controlOptions`."
            ),
        }

    skill_entry = installed_map.get(node["skill"]) if node.get("skill") else None
    return {
        "completed": False,
        "activeTask": active,
        "step": {
            "index": cursor,
            "total": len(pipeline),
            "iteration": iteration,
            **node,
            "stageLabel": stage_label,
            "skillPath": skill_entry["skillPath"] if skill_entry else None,
            "description": skill_entry["description"] if skill_entry else None,
        },
        "nextStep": next_node,
        "stepBar": bar,
        "usingSkills": [
            {"name": s["name"], "stage": s["stage"], "kind": s["kind"], "gateMode": s["gateMode"], "skillPath": s["skillPath"]}
            for s in using
        ],
        "skippedSkills": skipped,
        "bannerText": banner_text,
        "gate": gate,
    }


def migrate_active_task_if_legacy(active: dict | None, cfg: dict) -> dict | None:
    if not active or "pipeline" in active:
        return active
    installed = enabled_installed_skills(cfg)
    mode = active.get("mode", "Implement")
    pipeline = build_pipeline(mode, installed)
    legacy_phase = active.get("phase", "phase1")
    target_stage = {
        "phase1": "requirements",
        "gate1": "requirements",
        "phase2": "plan",
        "gate2": "plan",
        "phase3": "implement",
        "post": "implement",
        "verify": "verify",
    }.get(legacy_phase, "plan")
    cursor = 0
    for i, n in enumerate(pipeline):
        if n["stage"] == target_stage:
            cursor = i
            break
    migrated = {
        "mode": mode,
        "title": active.get("title", "Task"),
        "activeSkills": [s["name"] for s in installed],
        "skippedSkills": [],
        "pipeline": pipeline,
        "cursor": cursor,
        "completedSteps": [],
        "stack": active.get("stack"),
        "requestDoc": active.get("requestDoc"),
    }
    return migrated


def cmd_menu() -> dict:
    cfg = load_config()
    discovered = discover_unbound_local_skills(cfg)
    unclassified = [
        {
            "name": s["name"],
            "skillPath": resolve_skill_path(s["name"]),
            "description": read_description(resolve_skill_path(s["name"])),
            "current": {"stage": s["stage"], "kind": s["kind"], "gateMode": s["gateMode"]},
        }
        for s in cfg.get("skills", [])
        if s.get("needsClassification") and s.get("enabled", True)
    ]

    state = read_json(WORKFLOW_STATE, {"activeTask": None, "updatedAt": None})
    active = migrate_active_task_if_legacy(state.get("activeTask"), cfg)
    if active != state.get("activeTask"):
        state["activeTask"] = active
        write_json(WORKFLOW_STATE, state)

    options = list(MAIN_OPTIONS)
    resume_step = None
    if active:
        pipeline = active.get("pipeline") or []
        cursor = max(0, min(active.get("cursor", 0), len(pipeline) - 1)) if pipeline else 0
        resume_step = pipeline[cursor] if pipeline else None
        step_desc = step_short_label(resume_step) if resume_step else active.get("phase", "Plan")
        label = f"👉 Resume: {active.get('title', 'Task')} ({step_desc})"
        options = [label, "🧹 Discard Task"] + options

    out: dict = {
        "activeTask": active,
        "question": "What would you like to do?",
        "options": options,
    }
    if resume_step:
        out["resumeStep"] = resume_step
    if discovered or unclassified:
        out["discoveredSkills"] = discovered
        if unclassified:
            out["unclassifiedSkills"] = unclassified
        out["discoveryGate"] = dict(STATIC_GATES["confirmDiscovery"])
    return out


def cmd_start(
    mode: str,
    title: str,
    active_names: list[str] | None,
    skipped_names: list[str] | None,
) -> dict:
    cfg = load_config()
    all_enabled = enabled_installed_skills(cfg)
    if active_names is not None:
        allow = set(active_names)
        chosen = [s for s in all_enabled if s["name"] in allow]
        auto_skipped = [s["name"] for s in all_enabled if s["name"] not in allow]
        skipped = list(dict.fromkeys((skipped_names or []) + auto_skipped))
    else:
        if mode == "Refactor Code":
            chosen = [s for s in all_enabled if s["stage"] != "requirements"]
            skipped = [s["name"] for s in all_enabled if s["stage"] == "requirements"]
        else:
            chosen = all_enabled
            skipped = list(skipped_names or [])

    pipeline = build_pipeline(mode, chosen)
    state = {
        "activeTask": {
            "mode": mode,
            "title": title,
            "activeSkills": [s["name"] for s in chosen],
            "skippedSkills": skipped,
            "pipeline": pipeline,
            "cursor": 0,
            "iteration": 1,
            "completedSteps": [],
            "stack": None,
            "requestDoc": None,
        },
        "updatedAt": now_iso(),
    }
    write_json(WORKFLOW_STATE, state)
    return build_step_payload(state)


def cmd_current() -> dict:
    cfg = load_config()
    state = read_json(WORKFLOW_STATE, {"activeTask": None, "updatedAt": None})
    active = migrate_active_task_if_legacy(state.get("activeTask"), cfg)
    if not active:
        return {"activeTask": None, "menu": cmd_menu()}
    state["activeTask"] = active
    return build_step_payload(state)


def cmd_advance(skip: bool = False) -> dict:
    cfg = load_config()
    state = read_json(WORKFLOW_STATE, {"activeTask": None, "updatedAt": None})
    active = migrate_active_task_if_legacy(state.get("activeTask"), cfg)
    if not active:
        return {"completed": True, "menu": cmd_menu()}

    pipeline = active.get("pipeline") or []
    cursor = active.get("cursor", 0)
    if 0 <= cursor < len(pipeline):
        rec = {"id": pipeline[cursor]["id"], "status": "skipped" if skip else "done"}
        completed = [c for c in active.get("completedSteps", []) if c.get("id") != rec["id"]]
        completed.append(rec)
        active["completedSteps"] = completed

    next_cursor = cursor + 1
    if next_cursor >= len(pipeline):
        cmd_complete()
        return {"completed": True, "menu": cmd_menu()}

    active["cursor"] = next_cursor
    state["activeTask"] = active
    state["updatedAt"] = now_iso()
    write_json(WORKFLOW_STATE, state)
    return build_step_payload(state)


def trim_completed_from(active: dict, new_cursor: int) -> None:
    pipeline = active.get("pipeline") or []
    keep_ids = {pipeline[i]["id"] for i in range(max(0, min(new_cursor, len(pipeline))))}
    active["completedSteps"] = [c for c in active.get("completedSteps", []) if c.get("id") in keep_ids]


def cmd_back() -> dict:
    cfg = load_config()
    state = read_json(WORKFLOW_STATE, {"activeTask": None, "updatedAt": None})
    active = migrate_active_task_if_legacy(state.get("activeTask"), cfg)
    if not active:
        return {"activeTask": None, "menu": cmd_menu()}
    old_cursor = active.get("cursor", 0)
    new_cursor = max(0, old_cursor - 1)
    active["cursor"] = new_cursor
    if new_cursor < old_cursor:
        active["iteration"] = active.get("iteration", 1) + 1
        trim_completed_from(active, new_cursor)
    state["activeTask"] = active
    state["updatedAt"] = now_iso()
    write_json(WORKFLOW_STATE, state)
    return build_step_payload(state)


def cmd_goto(target: str) -> dict:
    cfg = load_config()
    state = read_json(WORKFLOW_STATE, {"activeTask": None, "updatedAt": None})
    active = migrate_active_task_if_legacy(state.get("activeTask"), cfg)
    if not active:
        return {"activeTask": None, "menu": cmd_menu()}
    pipeline = list(active.get("pipeline") or [])
    old_cursor = active.get("cursor", 0)
    matched_idx = None
    for i, node in enumerate(pipeline):
        if node["id"] == target or node["stage"] == target or node.get("skill") == target:
            matched_idx = i
            break

    # Dynamic insertion when looping back to `requirements` on a task that omitted or skipped it
    if matched_idx is None and target == "requirements":
        installed_req = [s for s in enabled_installed_skills(cfg) if s["stage"] == "requirements"]
        req_gates = [s for s in installed_req if s["kind"] == "gate"]
        if req_gates:
            new_nodes = [
                {
                    "id": f"requirements:{g['name']}",
                    "stage": "requirements",
                    "kind": "skill_gate",
                    "skill": g["name"],
                    "gateMode": g.get("gateMode") or "preview",
                }
                for g in req_gates
            ]
        else:
            new_nodes = [
                {
                    "id": "requirements",
                    "stage": "requirements",
                    "kind": "core_gate",
                    "skill": None,
                    "gateMode": None,
                }
            ]
        if installed_req:
            req_names = [s["name"] for s in installed_req]
            curr_active = list(active.get("activeSkills") or [])
            for rn in req_names:
                if rn not in curr_active:
                    curr_active.append(rn)
            active["activeSkills"] = curr_active
            active["skippedSkills"] = [s for s in (active.get("skippedSkills") or []) if s not in set(req_names)]
        pipeline = new_nodes + pipeline
        active["pipeline"] = pipeline
        old_cursor += len(new_nodes)
        matched_idx = 0

    if matched_idx is not None:
        active["cursor"] = matched_idx
        if matched_idx < old_cursor:
            active["iteration"] = active.get("iteration", 1) + 1
            trim_completed_from(active, matched_idx)

    state["activeTask"] = active
    state["updatedAt"] = now_iso()
    write_json(WORKFLOW_STATE, state)
    return build_step_payload(state)


def cmd_update(phase: str | None, stack: str | None, request_doc: str | None) -> dict:
    cfg = load_config()
    state = read_json(WORKFLOW_STATE, {"activeTask": None, "updatedAt": None})
    active = migrate_active_task_if_legacy(state.get("activeTask"), cfg) or {}
    if stack is not None:
        active["stack"] = stack
    if request_doc is not None:
        active["requestDoc"] = request_doc
    if phase is not None and active.get("pipeline"):
        target_stage = {
            "phase1": "requirements",
            "gate1": "requirements",
            "phase2": "plan",
            "gate2": "plan",
            "phase3": "implement",
            "post": "implement",
            "verify": "verify",
            "finalize": "finalize",
        }.get(phase, phase)
        for i, node in enumerate(active["pipeline"]):
            if node["id"] == target_stage or node["stage"] == target_stage:
                active["cursor"] = i
                break
    state["activeTask"] = active if active else None
    state["updatedAt"] = now_iso()
    write_json(WORKFLOW_STATE, state)
    return build_step_payload(state) if active else {"activeTask": None}


def cmd_complete() -> dict:
    state = {"activeTask": None, "updatedAt": now_iso()}
    write_json(WORKFLOW_STATE, state)
    return state


def cmd_settings() -> dict:
    cfg = load_config()
    overview: dict[str, list[dict]] = {st: [] for st in STAGES}
    enabled_names = set()
    disabled_local_names = set()

    for entry in sorted(cfg.get("skills", []), key=lambda x: (x.get("order", 50), x.get("name", ""))):
        st = entry.get("stage", "implement")
        name = entry.get("name", "")
        is_enabled = entry.get("enabled", True)
        sp = resolve_skill_path(name)
        if is_enabled:
            enabled_names.add(name)
        elif sp is not None:
            disabled_local_names.add(name)
        overview.setdefault(st, []).append({
            "name": name,
            "kind": entry.get("kind", "rule"),
            "gateMode": entry.get("gateMode"),
            "order": entry.get("order", 50),
            "enabled": is_enabled,
            "installed": sp is not None,
            "source": entry.get("source", DEFAULT_REPO),
        })

    local_installed = scan_installed_skills(LOCAL_SKILL_DIRS)
    global_installed = scan_installed_skills(GLOBAL_SKILL_DIRS)
    installed_unbound = []
    for n in sorted(set(local_installed.keys()) | set(global_installed.keys()) | disabled_local_names):
        if n not in enabled_names:
            scope = "local" if n in local_installed else "global"
            installed_unbound.append(f"{n} ({scope})")

    own_avail = [s["name"] for s in OWN_SKILLS if s["name"] not in enabled_names and s["name"] not in local_installed and s["name"] not in global_installed]
    ext_avail = [s["name"] for s in EXTERNAL_SKILLS if s["name"] not in enabled_names and s["name"] not in local_installed and s["name"] not in global_installed]

    add_prompts = []
    if installed_unbound:
        add_prompts.append({"question": "Enable Installed Skills (Local / Global)?", "options": installed_unbound + ["⏩ Skip", "🔙 Go Back", "🛑 Exit"]})
    if own_avail:
        add_prompts.append({"question": "Install Recommended Workflow Skills?", "options": own_avail + ["⏩ Skip", "🔙 Go Back", "🛑 Exit"]})
    if ext_avail:
        add_prompts.append({"question": "Install External Recommended Skills?", "options": ext_avail + ["⏩ Skip", "🔙 Go Back", "🛑 Exit"]})

    return {**STATIC_GATES["settings"], "overview": overview, "addPrompts": add_prompts}


def cmd_gate(name: str) -> dict:
    if name == "settings":
        return cmd_settings()
    if name in ("current", "gate1", "gate2", "post"):
        return cmd_current()
    return dict(STATIC_GATES[name])


def main() -> None:
    parser = argparse.ArgumentParser(description="Workflow state, discovery & dynamic pipeline helper")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("menu")
    sub.add_parser("current")
    sub.add_parser("back")
    sub.add_parser("complete")
    sub.add_parser("reset")

    p_adv = sub.add_parser("advance")
    p_adv.add_argument("--skip", action="store_true")

    p_goto = sub.add_parser("goto")
    p_goto.add_argument("--step", required=True)

    for alias in ("bind-skill", "add-skill"):
        p_bind = sub.add_parser(alias)
        p_bind.add_argument("--specs", "--names", dest="specs", nargs="+", required=True)
        p_bind.add_argument("--source", default=None)
        p_bind.add_argument("--stage", "--phase", dest="stage", choices=STAGES)
        p_bind.add_argument("--kind", choices=list(KINDS))
        p_bind.add_argument("--disable", action="store_true")

    p_rm = sub.add_parser("remove-skill")
    p_rm.add_argument("--name", required=True)
    p_rm.add_argument("--uninstall", action="store_true")

    p_start = sub.add_parser("start")
    p_start.add_argument("--mode", required=True)
    p_start.add_argument("--title", required=True)
    p_start.add_argument("--phase", default=None)  # kept for CLI backwards-compat
    p_start.add_argument("--active-skills", nargs="*", default=None)
    p_start.add_argument("--skipped-skills", nargs="*", default=None)

    p_update = sub.add_parser("update")
    p_update.add_argument("--phase")
    p_update.add_argument("--stack")
    p_update.add_argument("--request-doc")

    p_gate = sub.add_parser("gate")
    p_gate.add_argument("name", choices=[*STATIC_GATES.keys(), "current", "gate1", "gate2", "post"])

    p_skills = sub.add_parser("skills")
    p_skills.add_argument("--stage", "--phase", dest="stage", default=None)

    args = parser.parse_args()
    handlers = {
        "menu": cmd_menu,
        "current": cmd_current,
        "advance": lambda: cmd_advance(skip=args.skip),
        "back": cmd_back,
        "goto": lambda: cmd_goto(args.step),
        "bind-skill": lambda: cmd_bind_skill(args.specs, args.source, args.stage, args.kind, enabled=not args.disable),
        "add-skill": lambda: cmd_bind_skill(args.specs, args.source, args.stage, args.kind, enabled=not args.disable),
        "remove-skill": lambda: cmd_remove_skill(args.name, uninstall=args.uninstall),
        "start": lambda: cmd_start(args.mode, args.title, args.active_skills, args.skipped_skills),
        "update": lambda: cmd_update(args.phase, args.stack, args.request_doc),
        "complete": cmd_complete,
        "reset": cmd_complete,
        "gate": lambda: cmd_gate(args.name),
        "skills": lambda: cmd_skills(args.stage),
    }
    print(json.dumps(handlers[args.cmd](), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
