---
name: architect-react-clean
description: "Enforces React clean component architecture: root ui/ + flat layouts/ vs features/, feature-level services/ & schemas/, thin page/route composition shells, single-file components, and zero inline className in feature/page views. Use when creating, refactoring, or reviewing React components, features, pages, UI primitives, or folder structure."
---

# React Clean Component Architecture

Every UI and code element belongs to one layer. `[project]/` (your source root: `/` or `src/`) holds everything **shared across ≥2 features or app-wide**; `features/` holds single-domain modules; `layouts/` holds macro shells and spacing primitives; `ui/` holds all visual primitives and surface widgets; and `pages/` (or `routes/`) acts purely as thin, zero-`className` composition shells:

```text
[project]/                                 # Source root (/ or src/)
├── pages/[name].page.tsx                  # Route/Page composition shells (or routes/; ZERO inline className)
├── ui/                                    # Global UI Primitives & Surface Widgets (Cards, Dialogs, Badges, Buttons)
│   ├── [module]/[name].ui.tsx             # Custom UI primitives (raw CSS/Tailwind + local style maps allowed here)
│   └── [library]/[name].tsx               # Installed source UI libraries (e.g. ui/shadcn/* via components.json alias)
├── layouts/[name].layout.tsx              # Macro Shells & Spacing Primitives (PageLayout, Stack, Inline, Grid)
├── services/[name].service.ts             # App-wide API clients & transport services (used by ≥2 features)
├── hooks/[name].hook.ts                   # App-wide hooks used by ≥2 features
├── schemas/[name].schema.ts               # App-wide validation schemas (e.g. Zod) used by ≥2 features
├── types/[name].type.ts                   # App-wide shared types & interfaces
├── constants/[name].constant.ts           # App-wide shared constants & style maps
├── utils/[name].util.ts                   # App-wide shared pure helpers used by ≥2 features
└── features/[feature]/                    # Domain Feature Modules (single-feature scope only)
    ├── components/                        # Single-file [name].component.tsx (max 1-level [parent]/ group if >~150 lines)
    ├── services/[name].service.ts         # Feature API calls, queries & mutations
    ├── schemas/[name].schema.ts           # Feature-scoped validation schemas
    ├── hooks/                             # Feature-scoped hooks & store slices
    ├── types/                             # Feature-scoped domain types (not component Props)
    ├── constants/                         # Feature-scoped constants
    ├── utils/                             # Feature-scoped pure helpers
    └── [feature].feature.ts               # Public feature UI entrypoint (named exports of public components only)
```

> Co-locate unit/component tests (`*.test.ts`, `*.test.tsx`) next to the module under test.

## Reference Guides (Read as Needed)

| Reference File | When to Read |
| :--- | :--- |
| **[references/blueprints.md](references/blueprints.md)** | **Read when creating or editing `ui/`, `layouts/`, feature components, or `pages/`.** Code blueprints for `ui/`, `PageLayout`, `Stack`, single-file `.component.tsx`, `pages/`, and BAD vs. GOOD examples. |
| **[references/scaling-and-reuse.md](references/scaling-and-reuse.md)** | **Read when sharing code, adding UI primitives, or splitting large modules.** Zero UI Duplication (`HttpBadge` case study), 3-level Promotion Scale, and >~150-line module/component slicing. |

---

## Layer Rules

- **A. `ui/[module]/[name].ui.tsx` & `ui/[library]/*`**:
  - Visual building blocks and surface widgets (`Card`, `Dialog`, `Sheet`, `Tabs`, `Badge`, `Button`, `Input`, `Text`). Named exports; 1 file per custom primitive.
  - Keep primitive-only style maps inside `.ui.tsx` (or `ui/[module]/`); promote to `/constants/` only if shared across ≥2 primitives/features.
  - Configure `components.json` (`"aliases": { "ui": "@/ui/shadcn", "components": "@/ui" }`) so CLI-installed UI lives under `/ui/`—never create a root `/components/` folder. Direct `@/ui/[library]/*` imports in features/pages must pass **zero** `className`/`style` props.
- **B. `layouts/[name].layout.tsx`**:
  - Flat directory of macro structural shells (`pageLayout.layout.tsx`, `dashboardShell.layout.tsx`, `twoColumnSplit.layout.tsx`) and spacing primitives (`stack.layout.tsx`, `inline.layout.tsx`, `grid.layout.tsx`). Named exports; no surface widgets (`Card`, `Dialog`).
- **C. Root Shared Layers (`/services`, `/hooks`, `/schemas`, `/types`, `/constants`, `/utils`)**:
  - Code shared by **≥2 features** or app-wide. Direct file imports only (no `index.ts` barrels); named exports everywhere; one-way imports (`features/` → root, never root → `features/`).
- **D. `features/[feature]/`**:
  - **Components (`components/[name].component.tsx`)**: Single-file by default (`export function Name`), zero `className`/`style`, never spreads `{...props}`. Order top-to-bottom: (1) inline `Props` interface, (2) optional private `use[Name]` hook, (3) pure JSX view. Keep tiny (<30-line) sub-components as private functions in the same file.
  - **Max 1-Level Grouping**: If a component exceeds ~150 lines or has 4+ private sub-components, group flat inside `components/[parent]/` with `[parent]/[parent].component.tsx` as the sole public entrypoint (never nest `components/` inside `components/`). Extract `[parent].hook.ts` only if the hook needs isolation/tests.
  - **Feature Root Folders**: `services/`, `schemas/`, `hooks/`, `types/` (domain types only, not `Props`), `constants/`, `utils/`. Never place `.service.ts`, `.constant.ts`, or `.util.ts` inside `components/`.
  - **`[feature].feature.ts`**: Named exports of mountable public feature UI components only (never `index.ts`).
- **E. `pages/` (or `routes/`)**:
  - Thin composition shells only: compose `layouts/`, `ui/`, and `[feature].feature.ts` with zero `className`/`style`. Never deep-import `features/[feature]/components/**`, `hooks/`, or `utils/`.
- **F. Growing Module Slicing**:
  - When `.util.ts`, `.hook.ts`, or `.service.ts` outgrows ~150 lines, slice into `[name]/[name].<layer>.ts` (same-depth public entrypoint) + `camelCase` domain child files. Never use `index.ts`, `helper.ts`, or `common.ts`.

---

## Pre-Flight Verification Checklist

Before finishing any React implementation or refactor, verify:
1. **Zero `className` / `style`** in `.component.tsx` and `pages/` (use `ui/` and `layouts/` spacing primitives like `Stack`/`Inline`/`Grid`).
2. **Named exports everywhere** (no `index.ts` barrels; no `default` exports).
3. **Clean `components/` folders** (no `.service.ts`, `.constant.ts`, or `.util.ts` inside `components/`; max 1-level `[parent]/` grouping).
4. **Strict import boundaries** (no root → `features/` imports; no cross-feature component imports; `pages/` never deep-imports `features/*/components/**`).
5. **Single-source UI** (existing `ui/` primitives reused or extended rather than duplicated).
