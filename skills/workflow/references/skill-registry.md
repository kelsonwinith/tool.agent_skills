# Recommended Skills Catalog & `.agents/workflow.json`

## 1. Recommended Skills Catalog (Optional First-Run Setup)

Presented to the user on first run (when `.agents/workflow.json` does not exist) so they can choose which skills to install and bind:

| Skill Name | Source | Default Phase | Purpose |
| :--- | :--- | :--- | :--- |
| `docs-spec` | `kelsonwinith/tool.agent_skills` | `requirements` | Specs, Mermaid flowcharts, glossary, `docs/requests/`, doc linters |
| `architect-react-clean` | `kelsonwinith/tool.agent_skills` | `implement` | React/Next.js clean component architecture |
| `architect-go-hexagonal` | `kelsonwinith/tool.agent_skills` | `implement` | Go Hexagonal Architecture (Fiber v3, GORM, PostgreSQL) |
| `plan-edit` | `kelsonwinith/tool.agent_skills` | `implement` | Proposed File Tree preview & confirmation before editing |
| `git-commit` | `kelsonwinith/tool.agent_skills` | `verify` | Atomic commit splitting & Conventional Commits |

### External Recommended Skills

| Skill Name | Source | Default Phase | Purpose |
| :--- | :--- | :--- | :--- |
| `vercel-react-best-practices` | `vercel-labs/agent-skills` | `implement` | React & Next.js performance optimization rules |
| `vercel-composition-patterns` | `vercel-labs/agent-skills` | `implement` | Scalable React component composition patterns |
| `web-design-guidelines` | `vercel-labs/agent-skills` | `implement` | Web UI & accessibility design review |
| `agent-browser` | `vercel-labs/agent-browser` | `verify` | Browser automation for E2E verification |
| `skill-creator` | `anthropics/skills` | `implement` | Creating and evaluating agent skills |

---

## 2. `.agents/workflow.json` Schema

Stores all user-selected and custom skill bindings for the current project:

```json
{
  "skills": [
    {
      "name": "docs-spec",
      "source": "kelsonwinith/tool.agent_skills",
      "phase": "requirements"
    }
  ]
}
```

- `phase`: `"requirements"` | `"implement"` | `"verify"`
- `source`: GitHub repo (`owner/repo`) for `npx skills add <source> --skill <name> -y`, or `"local"` if already installed.

---

## 3. Install & Load Protocol

1. **Locate**: Check `<skill-name>/SKILL.md` in `.agents/skills/`, `.claude/skills/`, `.cursor/skills/`, `.agent/skills/`, `~/.agents/skills/`, or `~/.claude/skills/`.
2. **Install (only with user consent)**:
   ```bash
   npx skills add <source> --skill <skill-name> -y
   ```
   If `npx skills add` fails, show the exact error and ask via choice: **Retry** / **Skip** / **Cancel**.
3. **Load**: Read `<skill-name>/SKILL.md` directly from disk. Read `<skill-name>/references/*.md` on-demand only when needed.
