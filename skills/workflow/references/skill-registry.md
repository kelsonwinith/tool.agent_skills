# Recommended Skills Catalog & `.agents/workflow.json`

## 1. Canonical 5-Stage Skeleton

`/workflow` organizes tasks across 5 canonical stages (`plan` and `implement` always run; `requirements`, `verify`, and `finalize` activate dynamically when relevant skills are bound):

| Stage | Role | Default Behavior When Empty |
| :--- | :--- | :--- |
| `requirements` | Clarify/refine specs, flowcharts, ubiquitous language (`docs-spec`) | Omitted initially when empty (dynamically activated on `🔁 Refine Requirements` loop) |
| `plan` | Pre-edit architecture & file tree approval (`plan-edit` + `implement` rules) | Core `Confirm implementation plan?` gate |
| `implement` | Apply code changes with architecture/style `rule` skills, then review/loop | Core `Implementation complete` gate (`👉 Next` / `✅ Done`, `🔁 Refine Requirements`, or `Write-in` fix) |
| `verify` | Post-code testing, E2E checks, linting, or review (`agent-browser`) | Omitted |
| `finalize` | Post-verify shipping: atomic commits, PRs, changelogs (`git-commit`) | Omitted |

---

## 2. Recommended Skills Catalog

### Workflow Ecosystem Skills (`kelsonwinith/tool.agent_skills`)

| Skill Name | Default Stage | Kind | Gate Mode | Order | Purpose |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `docs-spec` | `requirements` | `gate` | `preview` | `10` | Specs, Mermaid flowcharts, glossary, `docs/requests/`, doc linters |
| `plan-edit` | `plan` | `gate` | `preview` | `10` | Proposed File Tree preview & confirmation before editing |
| `code-clean` | `implement` | `rule` | — | `10` | Long-term maintainability, project conventions, boy-scout refactoring (loaded in `plan` + `implement`) |
| `code-typesafe` | `implement` | `rule` | — | `10` | Strict static type safety, boundary parsing, discriminated unions (loaded in `plan` + `implement`) |
| `architect-react-clean` | `implement` | `rule` | — | `10` | React/Next.js clean component architecture (loaded in `plan` + `implement`) |
| `architect-go-hexagonal` | `implement` | `rule` | — | `10` | Go Hexagonal Architecture (Fiber v3, GORM, PostgreSQL) |
| `git-commit` | `finalize` | `gate` | `preview` | `10` | Atomic commit splitting & Conventional Commits confirmation |

### External Recommended Skills

| Skill Name | Source | Default Stage | Kind | Gate Mode | Purpose |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `vercel-react-best-practices` | `vercel-labs/agent-skills` | `implement` | `rule` | — | React & Next.js performance optimization rules |
| `vercel-composition-patterns` | `vercel-labs/agent-skills` | `implement` | `rule` | — | Scalable React component composition patterns |
| `web-design-guidelines` | `vercel-labs/agent-skills` | `implement` | `rule` | — | Web UI & accessibility design review |
| `agent-browser` | `vercel-labs/agent-browser` | `verify` | `gate` | `action` | Browser automation for E2E verification |
| `skill-creator` | `anthropics/skills` | `implement` | `rule` | — | Creating and evaluating agent skills |

---

## 3. `.agents/workflow.json` Schema

Stores project skill bindings (merged with auto-discovered project-local skills; legacy 3-phase configs with `"phase"` are automatically migrated on load):

```json
{
  "skills": [
    {
      "name": "plan-edit",
      "source": "kelsonwinith/tool.agent_skills",
      "stage": "plan",
      "kind": "gate",
      "gateMode": "preview",
      "order": 10,
      "enabled": true
    },
    {
      "name": "git-commit",
      "source": "kelsonwinith/tool.agent_skills",
      "stage": "finalize",
      "kind": "gate",
      "gateMode": "preview",
      "order": 10,
      "enabled": true
    }
  ]
}
```

- `stage`: `"requirements"` | `"plan"` | `"implement"` | `"verify"` | `"finalize"`
- `kind`: `"gate"` (interactive checkpoint; `/workflow` overrides sub-skill approval gates with icon-prefixed choices) | `"rule"` (guidelines applied inside `plan` / `implement`)
- `gateMode`: `"preview"` (prepare/write spec or plan preview first, confirm before code edits/commits) | `"action"` (confirm `⚡ Run` before heavy checks) | `null`
- `order`: integer execution order within the same stage (lower runs first; e.g. `git-commit` = `10` before `create-pr` = `20`)
- `enabled`: `true` | `false` (`false` suppresses auto-discovery re-prompts for ignored/disabled local skills)
- `source`: GitHub repo (`owner/repo`) for `npx skills add <source> --skill <name> -y`, or `"local"` if already installed on disk.

---

## 4. Discovery, Install & Load Protocol

1. **Auto-Discover (Project-Local)**: Scans `.agents/skills/`, `.claude/skills/`, `.cursor/skills/`, and `.agent/skills/` (excluding `workflow`). Unbound skills trigger a one-time `confirmDiscovery` gate on `menu` with AI-suggested `stage`/`kind`/`gateMode`. Global folders (`~/.agents/skills/`, `~/.claude/skills/`) remain opt-in via `🧰 Settings`.
2. **Install (only with user consent)**:
   ```bash
   npx skills add <source> --skill <skill-name> -y
   ```
   If `npx skills add` fails, show the exact error and ask via choice: **Retry** / **Skip** / **Cancel**.
3. **Load**: Read `<skill-name>/SKILL.md` from `skillPath` returned by `workflow_state.py`. Read `<skill-name>/references/*.md` on-demand only when needed.
