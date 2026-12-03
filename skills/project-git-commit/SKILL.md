---
name: project-git-commit
description: "Splits git changes into atomic Conventional Commits and confirms before committing. Use when asked to commit, stage, or write commit messages."
---

1. **Inspect**: `git status --porcelain`, `git diff --stat`, `git diff --cached --stat`, `git log -n 10 --oneline` (read `git diff <file>` only if unclear; exclude `.env*`/secrets).
2. **Split & Format**: Keep cohesive changes together (code+tests+docs); split unrelated `feat|fix|refactor|chore|ci|build|docs` (foundations/refactors first). Format `<type>(<scope>): <imperative ≤72 chars>` matching repo style.
3. **Confirm**: Show planned commits (`message` + files) and call `ask_question` / `AskUserQuestion` (never plain text) with: `Approve` | `Merge` | `Edit` | `Cancel`.
4. **Commit**: `git reset` first if splitting pre-staged files; run `git add -- <files> && git commit -m "<msg>"` (no `--no-verify`/`--amend`); verify with `git status -s` & `git log -n <n> --oneline`.
