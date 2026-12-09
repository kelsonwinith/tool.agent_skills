---
name: architect-react-clean
description: "Enforces React/Next.js clean component architecture: root ui/ + macro layouts/ vs features/, feature-level services/, SSR-only Next.js pages, zero inline className in feature/page views, and strict TypeScript hygiene."
---

# React Clean Component Architecture

Every UI and code element belongs to one layer. The project root holds everything **shared across ≥2 features or app-wide**; `features/` holds single-domain modules (with `services/` separated from `components/`); `layouts/` holds macro page/section shells only; `ui/` holds all visual primitives and surface widgets; and Next.js route files act purely as Server-Side Rendered (SSR), zero-`className` composition shells:

```text
[project]/
├── app/**/{page,layout,loading}.tsx       # Next.js SSR Routes (Server Components, ZERO inline className)
├── ui/                                    # Global UI Primitives & Surface Widgets (Cards, Dialogs, Badges, Buttons, Inputs)
│   ├── [module]/[name].ui.tsx             # Custom UI primitives (raw CSS/Tailwind allowed here)
│   └── [library]/[name].tsx               # Installed source UI libraries (e.g. ui/shadcn/* via components.json alias)
├── layouts/[category]/[name].layout.tsx   # Macro Structural Shells ONLY (page/, shell/, section/, split/, grid/)
├── services/[name].service.ts             # App-wide API clients & transport services (used by ≥2 features)
├── hooks/[name].hook.ts                   # App-wide hooks used by ≥2 features
├── types/[name].type.ts                   # App-wide shared types & interfaces
├── constants/[name].constant.ts           # App-wide shared constants & style maps
├── utils/[name].util.ts                   # App-wide shared pure helpers used by ≥2 features
└── features/[feature]/                    # Domain Feature Modules (single-feature scope only)
    ├── components/[name]/                 # 1 folder per component (.component.tsx + .hook.ts + .type.ts; ZERO className)
    ├── services/[name].service.ts         # Feature API calls, server loaders & Server Actions (RequestState<T>)
    ├── hooks/                             # Feature-scoped hooks & store slices
    ├── types/                             # Feature-scoped domain types
    ├── constants/                         # Feature-scoped constants
    ├── utils/                             # Feature-scoped pure helpers
    └── [feature].feature.ts               # Public feature UI entrypoint (exports feature components only)
```

## Topic Reference Guides (Read as Needed)

Load the relevant reference file before implementing that part of the task:

| Topic & Reference File | When to Read |
| :--- | :--- |
| **[references/layers-and-nextjs-routes.md](references/layers-and-nextjs-routes.md)** | **Read when building/editing `ui/`, `layouts/`, feature components/services, or Next.js routes.** Layer blueprints, `'use client'`/`'use server'` placement, SSR `page.tsx` data fetching, and zero-`className` BAD vs. GOOD examples. |
| **[references/ui-reuse-and-promotion.md](references/ui-reuse-and-promotion.md)** | **Read when adding visual elements or sharing code across features.** Zero UI duplication protocol, canonical `HttpBadge` case study, root vs. feature placement table, and the 3-level Promotion Scale. |
| **[references/module-slicing.md](references/module-slicing.md)** | **Read when splitting a large hook, service, utility, or parent component.** Same-depth public entrypoint rule (`[name]/[name].<layer>.ts`) and Level-1 sub-component folder structure. |
| **[references/type-safety.md](references/type-safety.md)** | **Read before writing TypeScript logic, hooks, or services.** Strict type hygiene rules (`RequestState<T>`, `null` over `undefined`, no `any`/`as`/`!`, hook default resolution, domain action handlers). |

---

## 1. Core Architecture Layers & Next.js SSR Routes

Full code blueprints live in [references/layers-and-nextjs-routes.md](references/layers-and-nextjs-routes.md).

- **A. UI System & Library Primitives (`/ui/[module]/[name].ui.tsx` & `/ui/[library]/*`)**:
  - **Custom Primitives (`/ui/[module]/[name].ui.tsx`)**: All visual building blocks and surface widgets (`button/`, `text/`, `badge/`, `input/`, `card/`, `dialog/`, `tabs/`). 1 file per component (`default` export). Only place (alongside `/ui/[library]/*` and `.layout.tsx`) where raw Tailwind/CSS classes live.
  - **Installed Source UI Libraries (`/ui/[library]/*`, e.g. `/ui/shadcn/*`)**: Configure `components.json` (`"aliases": { "ui": "@/ui/shadcn", "components": "@/ui" }`) so CLI-installed components live under `/ui/`—never create a root `/components/` folder. Routes and feature `.component.tsx` views may import `@/ui/[library]/*` directly **only** with zero `className`/`style` props; wrap in `/ui/[module]/[name].ui.tsx` whenever custom styling or variants are needed.
- **B. Macro Layout Containers (`/layouts/[category]/[name].layout.tsx`)**: Strictly macro structural skeletons grouped by category (`page/`, `shell/`, `section/`, `split/`, `grid/`). Accepts `children`/slots; variant class maps live in `/constants/layout.constant.ts`. Never put surface widgets (`Card`, `Dialog`, `Sheet`, `Tabs`) in `layouts/`—those belong in `ui/`.
- **C. App-Wide Shared Code (Root `/services`, `/hooks`, `/types`, `/constants`, `/utils`)**: Anything used by **≥2 features** lives at the project root. Direct file imports only (no `index.ts` barrels). One-way import direction: `features/` → root, never root → `features/`.
- **D. Feature Modules (`features/[feature]/`)**:
  - **Components (`components/[name]/`)**: 1 folder per component containing `[name].component.tsx` (`default` export, zero `className`), `[name].hook.ts` (named export), `[name].type.ts` (named export), and optional `.constant.ts` / `.util.ts`. **Never** place `.service.ts` inside `components/[name]/`.
  - **Services (`services/[name].service.ts`)**: Feature network requests, SSR data loaders, and Server Actions returning `RequestState<T>`. Decoupled from individual components so multiple components, hooks, and SSR pages can share them cleanly.
  - **Public UI Entrypoint (`[feature].feature.ts`)**: Exports public feature UI components only (never `index.ts`, and never mixes server-only services with `'use client'` components in the same barrel).
- **E. Next.js Page & Router Components (`app/**/page.tsx`, `app/**/layout.tsx`, `pages/**`)**:
  - **Always Server-Side Rendered (Server Components — NEVER `'use client'`)**: Client interactivity stays inside leaf `.component.tsx` feature components.
  - **Zero custom `className` or inline `style`**: No `<main className="...">` or raw styled HTML in route files.
  - **Strict Import Allowlist**:
    - UI & shells: `@/ui/[module]/[name].ui`, `@/ui/[library]/*` (zero `className`/`style`), `@/layouts/[category]/[name].layout`, and `@/features/[feature]/[feature].feature`.
    - SSR server data & types: `@/features/[feature]/services/[name].service`, `@/services/[name].service`, `@/features/[feature]/types/*`, and `@/types/*`.
    - **Never** deep-import `features/[feature]/components/**` or feature-private `hooks/` / `utils/`.
- **F. Growing Module Slicing**: When a `.util.ts`, `.hook.ts`, or `.service.ts` outgrows one focused file (~150+ lines or mixes independent responsibilities), slice it into a folder with one public entrypoint at the same path depth (`[name]/[name].util.ts`, `[name]/[name].service.ts`, `[name]/[name].hook.ts`) and descriptive `camelCase` internal child files. Never use `index.ts`, `helper.ts`, or `common.ts`. See [references/module-slicing.md](references/module-slicing.md).

---

## 2. The No-Inline-`className` Rule & UI Reuse

Both `.component.tsx` views and Next.js `page.tsx`/`layout.tsx` files must contain **zero `className` and zero `style` attributes**. See [references/layers-and-nextjs-routes.md](references/layers-and-nextjs-routes.md) and [references/ui-reuse-and-promotion.md](references/ui-reuse-and-promotion.md).

- **Single Source of Truth for Visuals**: Never create duplicate UI primitives for different placements. Reuse one canonical `/ui/[module]/[name].ui.tsx` primitive with size/variant props backed by `/constants/[name].constant.ts`.
- **1:1 Nesting & 3-Level Promotion Scale**:
  - **Level 1** (1 parent only): `features/[feature]/components/[parent]/components/[child]/` (no sibling or external imports).
  - **Level 2** (≥2 components in 1 feature): `features/[feature]/components/[child]/` (or `features/[feature]/services|hooks|types|constants|utils/`).
  - **Level 3** (≥2 features / app-wide): Promote (move, never copy) to root `/ui/`, `/layouts/`, `/services/`, `/hooks/`, `/types/`, `/constants/`, or `/utils/`.

---

## 3. Code Hygiene & Type-Safety

Full patterns and examples live in [references/type-safety.md](references/type-safety.md).

- **A. Explicit `null` over `undefined`**: Use `T | null` with explicit `null` initializers. `?` is only allowed on outer `Props` interfaces.
- **B–C. Strict types**: No `any`, no `@ts-ignore`/`@ts-expect-error`, no `as` casts (narrow with type guards in `.util.ts`), and no non-null assertions (`!`).
- **D–E. Hook boundary**: Resolve all optional props to concrete defaults inside `.hook.ts`; never spread `{...props}` to children.
- **F–G. Naming & constants**: Prefix booleans with `is`/`has`/`can`/`should`. Extract magic literals and class maps to `.constant.ts` (`SCREAMING_SNAKE_CASE`).
- **H. Explicit async state**: Every `.service.ts` function and store slice returns `RequestState<T>` (`{ status: "idle" | "loading" | "success" | "error", data: T | null, error: string | null }`) and never throws past its boundary.
- **I–J. Clean interfaces**: Zero unused declarations. Name prop handlers as domain actions (`onDeleteUser(userId)`), never DOM events (`onClick(e)`).
- **K–L. Architectural boundaries**: Zero duplicate UI primitives (§2) and SSR + zero-`className` + strict imports on Next.js routes (§1E).
