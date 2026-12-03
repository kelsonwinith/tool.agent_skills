# Recommended Skills Catalog & `.agents/workflow.json`

## 1. Recommended Skills Catalog (Optional First-Run Setup)

Presented to the user on first run (when `.agents/workflow.json` does not exist) so they can choose which skills to install and bind:

| Skill Name | Source | Default Phase | Default Stack | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `project-documentation` | `kelsonwinith/tool.agent_skills` | `requirements` | `all` | Specs, Mermaid flowcharts, glossary, `docs/requests/`, doc linters |
| `project-react-architecture` | `kelsonwinith/tool.agent_skills` | `implement` | `react` | React/Next.js clean component architecture & file tree |
| `project-go-architecture` | `kelsonwinith/tool.agent_skills` | `implement` | `go` | Go Hexagonal Architecture (Fiber v3, GORM, PostgreSQL) |

---

## 2. `.agents/workflow.json` Schema

Stores all user-selected and custom skill bindings for the current project:

```json
{
  "skills": [
    {
      "name": "project-documentation",
      "source": "kelsonwinith/tool.agent_skills",
      "phase": "requirements",
      "stack": "all"
    }
  ]
}
```

- `phase`: `"requirements"` | `"implement"` | `"verify"`
- `stack`: `"all"` | `"react"` | `"go"` (optional, defaults to `"all"`)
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
