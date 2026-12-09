---
name: code-clean
description: "Enforces long-term code maintainability, project-first conventions, root-cause design over one-off patches, and boy-scout refactoring of touched modules. Use whenever planning, writing, fixing, or refactoring code across any language or framework."
---

# Long-Term Maintainability & Boy-Scout Code Hygiene

Write every change for the team maintaining the codebase years from now—never as a tactical workaround just to pass a single prompt or test run.

## 1. Obey Project Best Practices First

Before writing or refactoring code, inspect the project's existing conventions, documentation, compiler/linter/formatter configs, and neighboring modules. Repository-established patterns, domain terminology, and layer boundaries always override generic defaults—conform to the codebase's existing style rather than introducing a second competing pattern.

## 2. Solve Root Causes — Never Bolt On One-Off Patches

- **Reshape over accrete**: When requirements evolve, reshape the underlying type, abstraction, or flow cleanly instead of stacking boolean mode flags, special-case `if` branches, or copy-pasted sibling functions.
- **Single source of truth**: Keep business rules, constants, validation, and data mappings in one canonical place so behavior cannot drift across duplicated call sites.
- **Explicit contracts & errors**: Use narrow, accurate types and explicit error handling at boundaries—avoid untyped escape hatches (`any`, blind casts), hidden mutable state, or swallowed errors.

## 3. Refactor What You Touch (Touched-File / Module Scope)

Leave every file and module you touch cleaner and simpler than you found it, while staying out of unrelated repo-wide churn:

- **Simplify local control flow**: Flatten deep nesting with guard clauses and early returns, split overloaded functions into small single-purpose units, and replace vague names or magic literals with domain-accurate identifiers.
- **Unify local duplication**: When touching a file/module that repeats logic (or when your change would add a duplicate branch), extract and consolidate it immediately.
- **Propagate cleaner internal contracts**: If simplifying an internal helper, hook, or method signature inside a touched module improves clarity, update its direct callers in the same change instead of wrapping an awkward legacy signature.

## 4. Delete Dead Weight & Obsolete Shims

Unused code actively misleads future readers. Inside touched files/modules, delete dead branches, unused imports/exports/types, commented-out code blocks, and backwards-compatibility wrappers/aliases whose internal callers have already been updated. Write comments only to explain non-obvious *why*, invariants, or trade-offs—never to narrate obvious code or archive deleted logic.

## 5. Verify Against Project Checks

Run the repository's existing typecheck, linter, formatter check, and targeted tests covering touched modules whenever available, and resolve every error or warning in the touched scope before finishing.
