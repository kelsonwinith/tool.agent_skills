---
name: architect-react-clean
description: "Enforces React clean component architecture: root ui/ + flat layouts/ vs features/, feature-level services/ & schemas/, thin page/route composition shells, single-file components, and zero inline className in feature/page views."
---

# React Clean Component Architecture

Every UI and code element belongs to one layer. The project source root (`/` or `src/`, written `[project]/` below) holds everything **shared across ≥2 features or app-wide**; `features/` holds single-domain modules; `layouts/` holds macro shells and spacing primitives; `ui/` holds all visual primitives and surface widgets; and route/page files act purely as thin, zero-`className` composition shells:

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

## Topic Reference Guides (Read as Needed)

Load the relevant reference file before implementing that part of the task:

| Topic & Reference File | When to Read |
| :--- | :--- |
| **[references/layers-and-routes.md](references/layers-and-routes.md)** | **Read when building/editing `ui/`, `layouts/`, feature components/services/schemas, or page/route shells.** Layer blueprints, import boundaries, and BAD vs. GOOD examples. |
| **[references/ui-reuse-and-promotion.md](references/ui-reuse-and-promotion.md)** | **Read when adding visual elements or sharing code across features.** Zero UI duplication protocol, canonical `HttpBadge` case study, root vs. feature placement table, and the 3-level Promotion Scale. |
| **[references/module-slicing.md](references/module-slicing.md)** | **Read when splitting a large hook, service, utility, or parent component.** Same-depth public entrypoint rule (`[name]/[name].<layer>.ts`) and flat 1-level component grouping. |

---

## 1. Core Architecture Layers & Routes

Full code blueprints live in [references/layers-and-routes.md](references/layers-and-routes.md).

- **A. UI System & Library Primitives (`/ui/[module]/[name].ui.tsx` & `/ui/[library]/*`)**:
  - **Custom Primitives (`/ui/[module]/[name].ui.tsx`)**: All visual building blocks and surface widgets (`button/`, `text/`, `badge/`, `input/`, `card/`, `dialog/`, `tabs/`). 1 file per component (**named** export). Keep primitive-only style maps inside the `.ui.tsx` file or `/ui/[module]/`; only promote to `/constants/` if shared across ≥2 primitives/features. This layer (alongside `/ui/[library]/*` and `.layout.tsx`) is where raw Tailwind/CSS classes live.
  - **Installed Source UI Libraries (`/ui/[library]/*`, e.g. `/ui/shadcn/*`)**: Configure `components.json` (`"aliases": { "ui": "@/ui/shadcn", "components": "@/ui" }`) so CLI-installed components live under `/ui/`—never create a root `/components/` folder. Routes and feature `.component.tsx` views may import `@/ui/[library]/*` directly **only** with zero `className`/`style` props; wrap in `/ui/[module]/[name].ui.tsx` whenever custom styling or variants are needed.
- **B. Macro Layout & Spacing Containers (`/layouts/[name].layout.tsx`)**: Flat directory of structural shells (`pageLayout.layout.tsx`, `dashboardShell.layout.tsx`, `twoColumnSplit.layout.tsx`) and spacing primitives (`stack.layout.tsx`, `inline.layout.tsx`, `grid.layout.tsx`). Accepts `children`/slots; named export. Never put surface widgets (`Card`, `Dialog`, `Sheet`, `Tabs`) in `layouts/`—those belong in `ui/`.
- **C. App-Wide Shared Code (Root `/services`, `/hooks`, `/schemas`, `/types`, `/constants`, `/utils`)**: Anything used by **≥2 features** lives at `[project]` root. Direct file imports only (no `index.ts` barrels). Named exports everywhere. One-way import direction: `features/` → root, never root → `features/`.
- **D. Feature Modules (`features/[feature]/`)**:
  - **Components (`components/[name].component.tsx`)**: Single-file by default, using **named** exports (`export function UserCard`) and zero `className`/never spreads `{...props}`. Structure top-to-bottom in 3 sections:
    1. Inline `Props` interface (`export interface UserCardProps`)
    2. Optional private view-model hook (`function useUserCard(props)` — omit if purely presentational)
    3. Pure JSX view
    - Keep tiny (<30-line) private sub-components as private functions in the same `.component.tsx`.
    - **~150-line soft limit:** When a component grows past ~150 lines or has 4+ private sub-components, group in **max 1 flat folder** `components/[parent]/` with `[parent]/[parent].component.tsx` as the sole public entrypoint (never nest `components/` inside `components/`). Extract `[parent].hook.ts` inside `[parent]/` only if the hook needs isolation or tests.
    - **Never** place `.service.ts`, `.constant.ts`, or `.util.ts` inside `components/`.
  - **Services (`services/[name].service.ts`)**: Feature API calls, queries, and mutations. Decoupled from components so multiple components, hooks, and pages can share them cleanly.
  - **Domain `schemas/`, `hooks/`, `types/`, `constants/`, `utils/`**: Live at feature root (`features/[feature]/`), not inside `components/`. Keep `Props` inline in `.component.tsx`, not in `features/[feature]/types/`.
  - **Public UI Entrypoint (`[feature].feature.ts`)**: Named exports of mountable public feature UI components only (never `index.ts`).
- **E. Page & Route Composition Shells (`pages/`, `routes/`, or router views)**:
  - **Thin Composition Only**: Pages/routes assemble `layouts/`, `ui/`, and feature components from `[feature].feature.ts`. Keep business logic, state management, and API calls inside feature `hooks/` and `services/`.
  - **Zero Custom `className` or Inline `style`**: No `<main className="...">` or raw styled HTML in page/route files; compose with `layouts/` and `ui/`.
  - **Strict Import Allowlist**:
    - UI & shells: `@/ui/[module]/[name].ui`, `@/ui/[library]/*` (zero `className`/`style`), `@/layouts/[name].layout`, and `@/features/[feature]/[feature].feature`.
    - Data, schemas & types: `@/features/[feature]/services/[name].service`, `@/services/[name].service`, `@/features/[feature]/schemas/*`, `@/features/[feature]/types/*`, and `@/types/*`.
    - **Never** deep-import `features/[feature]/components/**` or feature-private `hooks/` / `utils/`.
- **F. Growing Module Slicing**: When a `.util.ts`, `.hook.ts`, or `.service.ts` outgrows ~150 lines or mixes independent responsibilities, slice it into a folder with one public entrypoint at the same path depth (`[name]/[name].util.ts`, `[name]/[name].service.ts`, `[name]/[name].hook.ts`) and descriptive `camelCase` internal child files. Never use `index.ts`, `helper.ts`, or `common.ts`. See [references/module-slicing.md](references/module-slicing.md).

---

## 2. The No-Inline-`className` Rule & UI Reuse

Both `.component.tsx` views and page/route files must contain **zero `className` and zero `style` attributes** (use `layouts/` spacing primitives like `Stack`, `Inline`, `Grid` for layout gaps). See [references/layers-and-routes.md](references/layers-and-routes.md) and [references/ui-reuse-and-promotion.md](references/ui-reuse-and-promotion.md).

- **Single Source of Truth for Visuals**: Never create duplicate UI primitives for different placements. Reuse one canonical `/ui/[module]/[name].ui.tsx` primitive with size/variant props.
- **3-Level Promotion Scale**:
  - **Level 1** (1 parent only): Private function in `[parent].component.tsx` or flat sibling inside `features/[feature]/components/[parent]/` (only `[parent]/[parent].component.tsx` is imported externally).
  - **Level 2** (≥2 components in 1 feature): `features/[feature]/components/[child].component.tsx` (or `features/[feature]/services|schemas|hooks|types|constants|utils/`).
  - **Level 3** (≥2 features / app-wide): Promote (move, never copy) to `[project]` root (`/ui/`, `/layouts/`, `/services/`, `/schemas/`, `/hooks/`, `/types/`, `/constants/`, `/utils/`).
