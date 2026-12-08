---
name: docs-spec
description: "Requirement-polishing and documentation guardian. Drafts a request alignment summary in docs/requests/ first for user approval (adding flow diagrams only when user/interaction flow changes), then syncs matching docs/features/ and docs/context.md upon approval without creating bogus feature files for refactors."
license: MIT
compatibility: "Requires Python 3 (standard library only) to run bundled helpers in scripts/."
metadata:
  version: 2.2.0
---

# Request First, Sync Matching Docs on Approval, Code Last

Polishes user prompts against existing docs and code so user and AI align on intent **before** mutating canonical specs or application code.

## 1. Core Principles

1. **Request First, Tracked Docs Second, Code Last**:
   - **Before approval (Phase 1)**: Write **only** the proposal summary in `docs/requests/<NNN>-<kebab>.md` (gitignored human review log; AI writes only, never reads) and wait for confirmation. Do **not** create or edit `docs/features/`, `docs/context.md`, `docs/architecture.md`, or application code before the user approves.
   - **Right after approval (Phase 2 — mandatory post-confirmation action)**: Apply the approved doc updates to the matching tracked `docs/` files (`docs/features/`, `docs/context.md`, `docs/architecture.md`, `docs/decisions/`, `docs/README.md`) and run the linters **before** planning or writing application code.
2. **Classify Intent — Never Create Feature Files for Refactors**:

   | Request Type | Target Tracked `docs/` Action (Executed in Phase 2 After Approval) |
   | :--- | :--- |
   | **Refactor / Rename** (variables, functions, types, files, internal structure) | **NEVER create a new `docs/features/` file.** Update `docs/context.md` if canonical domain terminology changed, and edit existing `docs/features/*.md` or `docs/architecture.md` **in-place only where that renamed term/identifier appears**. If no tracked doc mentions it (pure code-internal rename), set `Document Reference` to `None (code-only refactor)` and touch zero `docs/features/` files. |
   | **Update / Fix Existing Feature** | **NEVER create a duplicate feature file.** Match the existing `docs/features/<NNN>-<kebab>.md` by feature name/domain and edit it **in-place** (bump `Document Version` and `Last Modified`). |
   | **Brand-New Feature** | Create `docs/features/<NNN>-<kebab>.md` via `new_doc.py features <name> --status Active` **only** when introducing a capability not covered by any existing feature doc, and add it to `docs/README.md` (`## Features Index`). |
   | **Remove Feature** | Delete the matching `docs/features/<NNN>-<kebab>.md`, remove its row from `docs/README.md`, and prune stale references across `docs/`. |

3. **Flow Diagrams Are Conditional (Only When User / Interaction Flow Changes)**:
   - Include `Flow Comparison` (`### Current Flow` vs. `### Proposed Flow` Mermaid blocks) in `docs/requests/` **only** when the request changes user interaction, UI/API request sequences, state transitions, or control-flow branching.
   - **Omit `Flow Comparison` completely** for variable/name refactors, type/schema renames, copy/config tweaks, or rule adjustments that do not change user or system interaction flow. Never invent placeholder "Before Refactor → After Refactor" diagrams.
   - Similarly, leave existing Mermaid blocks in `docs/features/*.md` untouched unless a flow path or a domain label inside a node actually changed (use `--no-flow` when scaffolding a purely declarative/non-flow feature spec).

## 2. Directory Structure & Bundled Scripts

- `docs/README.md`: Documentation map & `## Features Index`.
- `docs/context.md`: Canonical ubiquitous language (`Term | Meaning | Avoid`) & global invariants (`INV-*`).
- `docs/architecture.md`: Tech stack, component diagram & data models.
- `docs/features/<NNN>-<kebab>.md`: Canonical feature specs (`Purpose & Scope`, optional `Logic Flowchart`, `Requirements & Rules`, `Cross-Feature Conflict & Overlap Check`).
- `docs/decisions/<NNN>-<kebab>.md`: ADRs for irreversible architectural decisions.
- `docs/requests/<NNN>-<kebab>.md`: Gitignored human request review log (AI writes only, never reads).

Bundled helpers in `<skill-dir>/scripts/`:
- Bootstrap `docs/` (only if `docs/` is missing): `python3 <skill-dir>/scripts/init_docs.py --project-name "<Name>"`
- New request summary (no flow diagram): `python3 <skill-dir>/scripts/new_doc.py requests <kebab-title>`
- New request summary (with flow comparison): `python3 <skill-dir>/scripts/new_doc.py requests <kebab-title> --with-flow`
- New feature spec (Phase 2, brand-new feature only): `python3 <skill-dir>/scripts/new_doc.py features <kebab-name> --status Active [--no-flow]`
- New ADR (Phase 2, irreversible decision only): `python3 <skill-dir>/scripts/new_doc.py decisions <kebab-name>`

## 3. Execution Workflow

### Phase 1: Pre-Approval — Scan, Grill (if needed) & Draft `docs/requests/<NNN>-<kebab>.md`

1. **Scan**:
   - If `docs/` does not exist yet, run `init_docs.py` so `docs/requests/` and `docs/.gitignore` exist.
   - Read `docs/README.md`, `docs/context.md`, `docs/architecture.md`, `docs/features/*.md`, and `docs/decisions/*.md` (never read `docs/requests/`) alongside relevant codebase files to find matching features, terms, and potential conflicts.
2. **Grill (only if genuinely ambiguous)**:
   - If scope, behavior, or conflict resolution is unclear, ask concise numbered questions with recommended defaults and wait for answers before drafting the request file. (Skip grilling for clear refactors or well-specified changes.)
3. **Draft `docs/requests/<NNN>-<kebab>.md` First**:
   - Run `new_doc.py requests <kebab-title>` (pass `--with-flow` **only** if user interaction or runtime flow changes) and fill in:
     - **`## Overview`**: 1–2 sentence plain summary and intent classification (`Refactor / Rename`, `Update Existing Feature`, `New Feature`, or `Remove Feature`).
     - **`## Comparison Table`**: `Area / Context` | `Before (Current)` | `After (Proposed)` | `Document Reference` — list the exact tracked doc(s) that will be edited/created after approval (e.g., ``Update `docs/features/001-checkout.md` ``, ``Update `docs/context.md` ``, or `None (code-only refactor)`).
     - **`## Flow Comparison` *(include ONLY when user/interaction flow changes)***: Dual Mermaid blocks (`### Current Flow` vs. `### Proposed Flow`) using `classDef added fill:#064e3b,stroke:#34d399,stroke-width:3px,color:#ffffff;` and `classDef changed fill:#78350f,stroke:#fbbf24,stroke-width:3px,color:#ffffff;` (no emoji in node text).
     - **`## Conflict & Impact Check`**: Audit against existing `docs/features/*.md` and `docs/context.md`.
4. **Confirm With User**:
   - Reply briefly with a 1–2 sentence summary, which tracked `docs/` file(s) (if any) will be updated on approval, and a clickable link to `docs/requests/<NNN>-<kebab>.md`—never paste full comparison tables or Mermaid blocks into chat.
   - **Wait for user confirmation** (if the user asks for changes, update `docs/requests/<NNN>-<kebab>.md` in-place and re-confirm).

### Phase 2: Post-Approval Action — Sync Matching Tracked `docs/` Before Touching Code

Immediately once the user approves `docs/requests/<NNN>-<kebab>.md` (and **before** planning or editing application code):

1. **Apply Approved Tracked Doc Updates** matching `Document Reference` in the approved request:
   - **Refactor / Rename**: Update `docs/context.md` (`Term | Meaning | Avoid`, where canonical terms match code identifiers like `OrderItem` → `orderItem`) and edit matching `docs/features/*.md` or `docs/architecture.md` in-place where the renamed terms appear. Do **not** create a new feature file.
   - **Update Existing Feature**: Edit the matched `docs/features/<NNN>-<kebab>.md` in-place (bump `Document Version`, update `Last Modified`, update `FR-*` rules, conflict check, and flowchart if flow changed).
   - **Brand-New Feature**: If `docs/features/001-example-feature.md` is still the untouched bootstrap placeholder, delete it first so numbering starts at `001`; run `new_doc.py features <kebab-name> --status Active [--no-flow]`, replace all placeholders, and add a row to `docs/README.md` (`## Features Index`).
   - **Remove Feature**: Delete the feature doc, remove its row from `docs/README.md`, and clean up references.
2. **Validate Tracked Docs** (whenever any tracked file under `docs/` was modified):
   - Run `python3 <skill-dir>/scripts/docs_lint.py` and `python3 <skill-dir>/scripts/glossary_lint.py` (plus `adr_scan.py` if `docs/decisions/` changed) and fix any reported failures before moving on to code changes.
