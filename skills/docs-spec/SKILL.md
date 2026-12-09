---
name: docs-spec
description: "Requirement-polishing, gap-grilling, and documentation guardian. Audits prompts against existing docs/ and codebase across 5 dimensions (scope, edge cases/permissions, cross-feature collisions, glossary/invariants, architecture/ADRs), grills iteratively via structured choices until zero gaps or conflicts remain, drafts a request alignment summary in docs/requests/ for approval, and atomically syncs and lints tracked docs/ before any code is touched. Use whenever clarifying requirements, adding or changing features, checking feature conflicts, or maintaining project specs."
license: MIT
compatibility: "Requires Python 3 (standard library only) to run bundled helpers in scripts/."
metadata:
  version: 2.3.0
---

# Grill Until Zero Gaps, Request First, Sync Docs on Approval, Code Last

Eliminates silent assumptions, edge-case blind spots, and cross-feature contradictions **before** mutating canonical specs or application code. Tracked `docs/` describe what the system **is** right now; `docs/requests/` records the proposed delta under review.

## 1. Core Principles

1. **Grill Until Zero Gaps or Conflicts Remain**:
   - Never guess silently or paper over ambiguities when a request adds, changes, or removes behavior, domain terms, data models, or architecture.
   - Audit every request against both `docs/` and the codebase across all **5 Audit Dimensions** (§3, Phase 1.2) and run an iterative **Multi-Round Grill Loop** (§3, Phase 1.3) until every gap, edge case, and conflict has an explicit resolution.
   - **Fast-path exception**: Skip grilling **only** for pure code-internal refactors/renames that preserve all runtime behavior, user/API flows, ubiquitous language, global invariants (`INV-*`), and architecture.
2. **Request First, Tracked Docs Second, Code Last**:
   - **Phase 1 (Pre-Approval)**: Grill to zero gaps, then write **only** `docs/requests/<NNN>-<kebab>.md` (gitignored human review log; AI writes only, never reads) and ask for confirmation. Do **not** create or edit `docs/features/`, `docs/context.md`, `docs/architecture.md`, `docs/decisions/`, `docs/README.md`, or application code before approval.
   - **Phase 2 (Mandatory Post-Approval Sync)**: Immediately after approval—and **before** planning or writing application code—apply every primary and cascading update to tracked `docs/` files and pass all linters with exit code `0`.
3. **Classify Intent & Cascade Cross-Doc Impacts**:

   | Request Type | Target Tracked `docs/` Action (Executed Atomically in Phase 2 After Approval) |
   | :--- | :--- |
   | **Refactor / Rename** (variables, functions, types, files, internal structure) | **NEVER create a new `docs/features/` file.** Update `docs/context.md` if canonical domain terminology changed, and edit existing `docs/features/*.md` or `docs/architecture.md` **in-place only where the renamed identifier/term appears**. If no tracked doc mentions it, set `Document Reference` to `None (code-only refactor)`. |
   | **Update / Fix Existing Feature** | **NEVER create a duplicate feature file.** Edit the matched `docs/features/<NNN>-<kebab>.md` **in-place** (bump `Document Version` and `Last Modified`). If the feature already exists in code but is not yet in `docs/features/`, offer during grilling to reverse-engineer its baseline spec into `docs/features/` as part of Phase 2 (without blocking on unrelated undocumented features). |
   | **Brand-New Feature** | Delete `docs/features/001-example-feature.md` (and its `docs/README.md` row) first if still untouched so real specs start at `001`. Create `docs/features/<NNN>-<kebab>.md` via `new_doc.py features <name> --status Active [--no-flow]` and register it in `docs/README.md` (`## Features Index`). |
   | **Remove Feature** | Delete `docs/features/<NNN>-<kebab>.md`, remove its row from `docs/README.md`, and prune all links and `features/<NNN>-*.md` references across tracked `docs/`. |
   | **Cascading Conflict Override** | Whenever an approved change intentionally overrides a rule/state in a sibling `docs/features/*.md`, modifies a `Term` / `INV-*` in `docs/context.md`, alters `docs/architecture.md`, or supersedes an `Accepted` ADR in `docs/decisions/`, list **every** affected file in `Comparison Table` and update all of them atomically in Phase 2. |

4. **Flow Diagrams Are Conditional (Only When User / Interaction Flow Changes)**:
   - Pass `--with-flow` for `docs/requests/` (`### Current Flow` vs. `### Proposed Flow`) **only** when user interaction, UI/API request sequences, state transitions, or control-flow branching changes.
   - **Omit `Flow Comparison` completely** for variable/type renames, internal refactors, copy/config tweaks, or declarative rule adjustments that leave interaction paths unchanged. Never invent placeholder `"Before Refactor -> After Refactor"` diagrams.
   - Leave existing Mermaid diagrams in `docs/features/*.md` untouched unless a flow path or domain label inside a node changed; pass `--no-flow` when scaffolding purely declarative feature specs.

## 2. Directory Structure & Bundled Scripts

- `docs/README.md`: Documentation map & 1:1 `## Features Index`.
- `docs/context.md`: Canonical ubiquitous language (`Term | Meaning | Avoid`, matching code identifiers) & global invariants (`INV-*`).
- `docs/architecture.md`: Tech stack, component diagram & data models.
- `docs/features/<NNN>-<kebab>.md`: Feature specs (`Purpose & Scope` with explicit `Out of Scope`, optional `Logic Flowchart`, `Requirements, Edge Cases & Permissions` (`FR-*` + `EC-*`), `Cross-Feature Conflict & Overlap Check`).
- `docs/decisions/<NNN>-<kebab>.md`: ADRs for irreversible architectural or technology decisions.
- `docs/requests/<NNN>-<kebab>.md`: Gitignored human alignment review log (AI writes only, never reads).

Helpers in `<skill-dir>/scripts/`:
- Bootstrap `docs/` (when missing): `python3 <skill-dir>/scripts/init_docs.py --project-name "<Name>"`
- New request summary: `python3 <skill-dir>/scripts/new_doc.py requests <kebab-title> [--with-flow]`
- Self-lint drafted request (Phase 1): `python3 <skill-dir>/scripts/docs_lint.py --request docs/requests/<NNN>-<kebab>.md`
- New feature spec (Phase 2): `python3 <skill-dir>/scripts/new_doc.py features <kebab-name> --status Active [--no-flow]`
- New ADR (Phase 2): `python3 <skill-dir>/scripts/new_doc.py decisions <kebab-name> --status Active`
- Validate tracked docs (Phase 2):
  - `python3 <skill-dir>/scripts/docs_lint.py [--require-features]`
  - `python3 <skill-dir>/scripts/glossary_lint.py docs/context.md --scan docs --strict`
  - `python3 <skill-dir>/scripts/adr_scan.py`

## 3. Execution Workflow

### Phase 1: Scan, Grill to Zero Gaps/Conflicts & Draft `docs/requests/<NNN>-<kebab>.md`

1. **Deep Scan (`docs/` + Codebase)**:
   - If `docs/` is missing, run `init_docs.py` first so `docs/requests/` and `docs/.gitignore` exist.
   - Read `docs/README.md`, `docs/context.md`, `docs/architecture.md`, all `docs/features/*.md`, and all `docs/decisions/*.md` (**never** read `docs/requests/`).
   - Inspect relevant codebase files (routes, handlers, domain models, UI state, existing tests) so undocumented features and implicit code constraints are audited alongside tracked docs.
2. **5-Dimension Gap & Conflict Audit**:
   Check the request against every dimension below before deciding whether you are ready to draft `docs/requests/`:
   - **D1 — Scope & Non-Goals**: Are trigger conditions, inputs/outputs, happy-path outcomes, and explicit **Out of Scope** exclusions unambiguous? If modifying an undocumented legacy feature in code, decide whether to baseline it into `docs/features/`.
   - **D2 — Edge Cases, Errors & Permissions (`EC-*`)**: Are validation failures, empty/loading/timeout states, concurrency/idempotency rules, state-transition guards, and auth/role permissions defined?
   - **D3 — Cross-Feature Collisions**: Does the change contradict any `FR-*` or `EC-*` rule, shared state lifecycle, or side effect in existing `docs/features/*.md` or adjacent codebase features?
   - **D4 — Ubiquitous Language & Global Invariants**: Does the request introduce new domain terms (which must map 1:1 to code identifiers in `docs/context.md`), use any `Avoid` synonym, or violate any `INV-*` invariant?
   - **D5 — Architecture, Data Models & ADRs**: Does it alter entities/fields or components in `docs/architecture.md`, conflict with an `Accepted` ADR, or introduce an irreversible architectural/dependency choice requiring a new ADR in `docs/decisions/`?
3. **Multi-Round Grill Loop (Repeat Until All 5 Dimensions Pass)**:
   - Skip this loop **only** when the fast-path exception (§1.1) holds across all 5 dimensions.
   - **Ask 1–4 high-impact questions per round** via `ask_question` / `AskUserQuestion` (fall back to concise numbered questions only if no structured choice tool is available):
     - Put the best codebase/doc-grounded recommendation first, prefixed with `(Recommended)`, and state the brief reason.
     - Cite exact collisions by ID and file path (e.g. *"Conflicts with `FR-002` in `docs/features/002-checkout.md`"* or *"Violates `INV-001` in `docs/context.md`"*).
   - **Re-scan between rounds**: Whenever an answer opens a new branch or touches another module/feature, inspect the newly affected code/docs and run another question round until **zero** unresolved gaps or conflicts remain across D1–D5.
   - **"Use defaults" safety rule**: If the user replies *"use defaults"* / *"you decide"*, apply `(Recommended)` defaults to open design details and `EC-*` edge cases—**EXCEPT** explicit contradictions with existing `FR-*` rules, `INV-*` invariants, or `Accepted` ADRs. Those conflicts **always** require an explicit user choice and cascade into Phase 2 doc updates.
4. **Draft & Self-Lint `docs/requests/<NNN>-<kebab>.md`**:
   - Once D1–D5 are 100% resolved, run `new_doc.py requests <kebab-title>` (add `--with-flow` **only** when user/interaction flow changes) and fill every section:
     - **`Intent`** & **`## 1. Overview & Scope`**: Classification, 1–2 sentence summary, and explicit `Out of Scope` items.
     - **`## 2. Comparison Table`**: `Area / Context | Before (Current) | After (Proposed) | Document Reference` covering the primary target **plus every cascading doc update** (sibling `docs/features/*.md`, `docs/context.md`, `docs/architecture.md`, `docs/decisions/*.md`, `docs/README.md`, or `None (code-only refactor)`).
     - **`## 3. Flow Comparison` *(only with `--with-flow`)***: Dual Mermaid blocks (`### Current Flow` vs. `### Proposed Flow`) using `classDef added fill:#064e3b,stroke:#34d399,stroke-width:3px,color:#ffffff;` and `classDef changed fill:#78350f,stroke:#fbbf24,stroke-width:3px,color:#ffffff;` (no emoji in node text).
     - **`## Resolved Gaps, Edge Cases & Conflict Audit`**: Summarize grilling decisions, `EC-*` edge/permission behaviors, audited docs/code modules, and conflict resolutions.
   - Run `python3 <skill-dir>/scripts/docs_lint.py --request docs/requests/<NNN>-<kebab>.md` and fix any failure before presenting to the user.
5. **Confirm With User**:
   - Output a brief 1–2 sentence summary, the exact tracked `docs/` file(s) to be created/updated/deleted/superseded on approval, and a clickable link to `docs/requests/<NNN>-<kebab>.md`—never paste full comparison tables or Mermaid diagrams in chat.
   - Call `ask_question` / `AskUserQuestion` with `Approve` | `Revise` | `Cancel` (if no choice tool exists, wait for plain-text confirmation). On `Revise` or write-in changes, resolve any newly introduced conflict, update `docs/requests/<NNN>-<kebab>.md` in-place, re-run `--request` lint, and re-confirm.

### Phase 2: Post-Approval Action — Atomic Sync & Strict Validation Before Code

Immediately after approval—and **before** planning or editing application code:

1. **Apply Every Approved Primary & Cascading `docs/` Update**:
   - Execute all `Document Reference` targets from the approved `Comparison Table`:
     - **New / Baselined Feature**: Delete untouched `docs/features/001-example-feature.md` (and its `docs/README.md` row) first if still present; scaffold via `new_doc.py features <kebab-name> --status Active [--no-flow]`, populate `Purpose & Scope`, `FR-*` + `EC-*` rules, and `Cross-Feature Conflict & Overlap Check`, and add its row to `docs/README.md` (`## Features Index`).
     - **Updated / Cascaded Feature(s)**: Edit primary and affected sibling `docs/features/*.md` in-place (`Document Version` bump, `Last Modified`, updated `FR-*`/`EC-*` rules, conflict resolution, and flowchart if flow changed).
     - **Removed Feature**: Delete the feature spec, remove its `docs/README.md` row, and prune all links and `features/<NNN>-*.md` mentions across `docs/`.
     - **Glossary, Invariants, Architecture & ADRs**: Sync `docs/context.md` (`Term | Meaning | Avoid` + `INV-*`), `docs/architecture.md`, and `docs/decisions/*.md` (scaffold new ADRs via `new_doc.py decisions <name> --status Active` and update overridden ADRs' `## Status` to `Superseded by ADR-<NNN>`).
2. **Pass Strict Validators (Must Exit `0` Before Planning/Writing Code)**:
   - Run `python3 <skill-dir>/scripts/docs_lint.py` (pass `--require-features` whenever any feature spec was created or updated).
   - Run `python3 <skill-dir>/scripts/glossary_lint.py docs/context.md --scan docs --strict` (ensures zero `Avoid` synonyms appear anywhere in tracked `docs/`).
   - If `docs/decisions/` contains ADRs, run `python3 <skill-dir>/scripts/adr_scan.py`.
   - Fix every `FAIL` (unfilled placeholders, missing `README.md` Features Index entries, leftover `001-example-feature.md`, broken links, stale deleted-feature references, or avoided glossary terms) before proceeding to implementation planning or code edits.
