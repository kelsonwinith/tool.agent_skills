---
name: docs-spec
description: "Requirement-polishing and documentation guardian. Polishes user prompts against the codebase into tracked feature specs (docs/features/) with Mermaid flowcharts, verifies cross-feature conflicts, syncs ubiquitous language (docs/context.md), and writes Before/After review summaries to docs/requests/."
license: MIT
compatibility: "Requires Python 3 (standard library only) to run bundled helpers in scripts/."
metadata:
  version: 2.1.0
---

# Requirements First, Code Later

Polishes user requests against the codebase into clear, git-tracked specifications so user and AI share the exact same understanding before writing application code.

## Core Rule: Canonical Specs First, Request Summary Second, Code Last

- **Tracked Source of Truth (`docs/features/`, `docs/context.md`, `docs/architecture.md`, `docs/decisions/`, `docs/README.md`)**: Every new feature, behavior change, or requirement refinement **must first be created or updated directly in `docs/features/<NNN>-<kebab>.md`** (and synced to `docs/README.md` + `docs/context.md`) **before** asking for user confirmation.
- **Gitignored Review Log (`docs/requests/<NNN>-<kebab>.md`)**: `docs/requests/` is gitignored and exists solely as a human-friendly Before/After review summary of the changes you just made to the tracked `docs/` files (AI writes here, never reads). **Never create a `docs/requests/` file without first creating or updating the corresponding `docs/features/` spec.**

## 1. Directory Structure & Bundled Scripts

- `docs/README.md`: Documentation map & `## Features Index` table.
- `docs/context.md`: Canonical ubiquitous language (`Term | Meaning | Avoid`) & global invariants (`INV-*`).
- `docs/architecture.md`: High-level tech stack, component diagram & data models.
- `docs/features/<NNN>-<kebab>.md`: Canonical feature specs (Mermaid flowchart, `FR-*` rules, conflict audit).
- `docs/decisions/<NNN>-<kebab>.md`: ADRs for irreversible architectural choices.
- `docs/requests/<NNN>-<kebab>.md`: Gitignored human alignment summaries (AI writes only, never reads).

Always use `<skill-dir>/scripts/` to scaffold and validate templates:
- Bootstrap tree: `python3 <skill-dir>/scripts/init_docs.py --project-name "<Name>"`
- New feature spec: `python3 <skill-dir>/scripts/new_doc.py features <kebab-name> --status Active`
- New decision (ADR): `python3 <skill-dir>/scripts/new_doc.py decisions <kebab-name>`
- New request summary: `python3 <skill-dir>/scripts/new_doc.py requests <kebab-name>`

## 2. Workflow (Execute Steps 1–6 in Order Before Confirmation)

1. **Scan & Bootstrap**:
   - Read existing `docs/README.md`, `docs/context.md`, `docs/architecture.md`, `docs/features/*.md`, `docs/decisions/*.md` (never read `docs/requests/`) and inspect relevant codebase files.
   - If `docs/` is missing, run `init_docs.py`. Remove the starter placeholder `docs/features/001-example-feature.md` before scaffolding the project's first real feature so numbering starts at `001`. (If code already exists, document baseline terms/architecture/features first.)
2. **Grill (if new or ambiguous)**:
   - If scope, edge cases, or cross-feature interactions are unclear, ask numbered clarifying questions with recommended defaults and wait for answers before writing specs.
3. **Create or Update Canonical Feature Spec (`docs/features/<NNN>-<kebab>.md`) — REQUIRED**:
   - **New feature**: Run `new_doc.py features <kebab-name> --status Active`, replace every template placeholder with real `1. Purpose & Scope`, `2. Logic Flowchart` (Mermaid), `3. Requirements & Rules` (`FR-001`…), and `4. Cross-Feature Conflict & Overlap Check`, and add a row to `docs/README.md` (`## Features Index`).
   - **Existing feature change / refinement**: Edit the matching `docs/features/<NNN>-<kebab>.md` in-place—bump `**Document Version**`, update `**Last Modified**`, and update its flowchart, `FR-*` rules, and conflict check.
   - **Architecture / Decisions (when affected)**: Update `docs/architecture.md` if components or data models change; add an ADR via `new_doc.py decisions <kebab-name>` for irreversible architectural decisions.
4. **Sync Ubiquitous Language (`docs/context.md`)**:
   - Add or update domain terms (`| Term | Meaning | Avoid |`) and global invariants (`INV-*`) in `docs/context.md` so canonical terms match code identifiers (`OrderItem` → `orderItem`).
5. **Validate Tracked Docs**:
   - Run `python3 <skill-dir>/scripts/docs_lint.py --require-features` and `python3 <skill-dir>/scripts/glossary_lint.py` (plus `adr_scan.py` when `docs/decisions/` has ADRs). Resolve any `FAIL` or unfilled template warnings before proceeding.
6. **Write Alignment Summary (`docs/requests/<NNN>-<kebab>.md`) & Confirm**:
   - Run `new_doc.py requests <kebab-title>` and fill in:
     - **Overview**: 1–2 sentence plain summary.
     - **Comparison Table**: `Area / Context` | `Before (Current)` | `After (Proposed)` | `Document Reference` (pointing to the exact `docs/features/<NNN>-<kebab>.md`, `docs/context.md`, or `docs/architecture.md` files updated in Steps 3–4).
     - **Flow Comparison**: Dual Mermaid blocks (`### Current Flow` vs `### Proposed Flow`) highlighting additions/changes with `classDef added fill:#064e3b,stroke:#34d399,stroke-width:3px,color:#ffffff;` and `classDef changed fill:#78350f,stroke:#fbbf24,stroke-width:3px,color:#ffffff;` (no emoji in node text).
     - **Conflict Check**: Audit results across `docs/features/`.
   - **Ask for Confirmation**: In chat, keep output brief and link **both** the updated canonical feature spec(s) (`docs/features/<NNN>-<kebab>.md`) **and** the alignment summary (`docs/requests/<NNN>-<kebab>.md`)—do **not** dump the full comparison table or Mermaid diagrams into terminal chat. **Wait for user confirmation before writing any application code** (if the user asks for revisions, update **both** `docs/features/...` and `docs/requests/...` before re-confirming).

## 3. Feature Removals

When a feature is removed, delete its `docs/features/<NNN>-<kebab>.md` file, remove its row from `docs/README.md`, prune stale references across `docs/`, and record the removal in a new `docs/requests/<NNN>-<kebab>.md` summary.

## 4. Validators Reference

- `python3 <skill-dir>/scripts/docs_lint.py [--require-features]`: Validates directory layout, headers, Mermaid flowcharts, conflict sections, and ensures `docs/features/` contains real feature specs.
- `python3 <skill-dir>/scripts/glossary_lint.py [--scan <path> ...]`: Validates `docs/context.md` ubiquitous language table and scans for avoided synonyms.
- `python3 <skill-dir>/scripts/adr_scan.py`: Validates sequential ADR numbering and required sections in `docs/decisions/`.
