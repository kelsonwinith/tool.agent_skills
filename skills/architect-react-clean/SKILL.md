---
name: architect-react-clean
description: "Enforces React/Next.js clean component architecture: layer placement (root shared vs features/), SSR-only Next.js pages, zero inline className in feature/page components, and strict TypeScript hygiene."
---

# React Clean Component Architecture

Every UI and code element belongs to exactly one layer. The project root holds everything **shared across features or used app-wide**; `features/` holds only what belongs to a single domain; and Next.js route/page files act purely as Server-Side Rendered (SSR), zero-`className` composition shells:

```text
[project]/
├── app/**/{page,layout,loading}.tsx       # Next.js SSR Routes (Server Components, ZERO inline className; imports only ui/*, .layout, & [feature].feature)
├── ui/                                    # Global UI System & Installed UI Libraries (ONLY place alongside layouts/ where raw CSS lives)
│   ├── [module]/[name].ui.tsx             # Custom UI primitives (button/, text/, badge/, input/)
│   └── [library]/[name].tsx               # Installed source UI libraries (e.g. ui/shadcn/button.tsx via components.json alias)
├── layouts/[category]/[name].layout.tsx   # Pure Structural Containers (categorized)
├── hooks/[name].hook.ts                   # App-wide hooks used by ≥2 features
├── types/[name].type.ts                   # App-wide Shared Types & Interfaces
├── constants/[name].constant.ts           # App-wide Shared Constants & Config
├── utils/[name].util.ts                   # App-wide shared helpers used by ≥2 features
└── features/[feature]/                    # Domain Feature Modules (single-feature only)
    ├── components/[name]/                 # 1 folder per component (ZERO inline className)
    ├── hooks/                             # Feature-scoped hooks & store slices
    ├── types/                             # Feature-scoped domain types
    ├── constants/                         # Feature-scoped constants
    ├── utils/                             # Feature-scoped helpers
    └── [feature].feature.ts               # Public feature entrypoint (only path pages/features may import)
```

## Topic Reference Guides (Read as Needed)

Each topic has a dedicated reference file with complete code templates and `❌ BAD` vs. `✅ GOOD` examples. Load the relevant file before implementing that part of the task:

| Topic & Reference File | When to Read |
| :--- | :--- |
| **[references/layers-and-nextjs-routes.md](references/layers-and-nextjs-routes.md)** | **Read when building/editing `.ui.tsx`, `.layout.tsx`, feature components, or Next.js routes.** Full code blueprints, `'use client'`/`'use server'` placement, SSR `page.tsx` rules, and zero-`className` BAD vs. GOOD examples. |
| **[references/ui-reuse-and-promotion.md](references/ui-reuse-and-promotion.md)** | **Read when adding visual elements (badges, buttons, tags, inputs) or sharing code across features.** Zero UI duplication protocol, canonical `HttpBadge` case study, root vs. feature placement table, and the 3-level Promotion Scale. |
| **[references/module-slicing.md](references/module-slicing.md)** | **Read when splitting a growing component, hook, utility, or service.** Semantic subfolder rules (`.rule.ts`, `.geometry.ts`, `.factory.ts`, `.mapper.ts`, `.parser.ts`, `.format.ts`, `.export.ts`, `.slice.ts`, `.selector.ts`, `.provider.ts`) and code examples. |
| **[references/type-safety-and-comments.md](references/type-safety-and-comments.md)** | **Read before writing TypeScript logic, hooks, services, or doc comments.** Rules 4A–4L (`RequestState<T>`, `null` over `undefined`, no `any`/`as`/`!`, hook defaults, action handlers) and the 5-line `what`/`param`/`return` doc block standard. |

---

## 1. Core Architecture Layers & Next.js SSR Routes

Full code examples for every layer live in [references/layers-and-nextjs-routes.md](references/layers-and-nextjs-routes.md).

- **A. UI System & Library Primitives (`/ui/[module]/[name].ui.tsx` & `/ui/[library]/*`)**:
  - **Custom Primitives (`/ui/[module]/[name].ui.tsx`)**: Presentational building blocks (`button/`, `text/`, `badge/`, `input/`). 1 file per component (`default` export). Only place (alongside `.layout.tsx` and installed `/ui/[library]/*`) where raw Tailwind/CSS classes live. Context-neutral and server-renderable by default.
  - **Installed Source UI Libraries (`/ui/[library]/*`, e.g. `/ui/shadcn/*`)**: Libraries copied directly into project source (shadcn/ui, Magic UI, Aceternity, etc.) live in a named library subfolder under `/ui/` (configure `components.json` `"aliases": { "ui": "@/ui/shadcn", "components": "@/ui" }`—never create a root `/components/` folder). Both Next.js routes and feature `.component.tsx` views may import `@/ui/[library]/*` directly **only** with zero `className`/`style` props; if custom classes or variants are needed, wrap it in `/ui/[module]/[name].ui.tsx`.
- **B. Layout Containers (`/layouts/[category]/[name].layout.tsx`)**: Pure structural containers grouped by category (`page/`, `card/`, `flex/`, `grid/`, `dialog/`, `panel/`). Accepts `children`/slots; variant class maps live in `/constants/layout.constant.ts`.
- **C. App-Wide Shared Code (Root `/hooks`, `/types`, `/constants`, `/utils`)**: Anything used by **≥2 features** lives at the project root. Direct file imports only (no `index.ts` barrels). One-way import direction: `features/` → root, never root → `features/`.
- **D. Feature Components (`features/[feature]/components/[name]/`)**: 1 folder per component containing `[name].component.tsx` (`default` export, zero `className`), `[name].hook.ts` (named export), `[name].type.ts` (named export), and optional `.constant.ts`, `.util.ts`, `.service.ts`. Public feature APIs are exported via `[feature].feature.ts` (never `index.ts`).
- **E. Next.js Page & Router Components (`app/**/page.tsx`, `app/**/layout.tsx`, `pages/**`)**:
  - **Always Server-Side Rendered (Server Components — NEVER `'use client'`)**: Client state/interactivity stays inside leaf `.component.tsx` feature components.
  - **Zero custom `className` or inline `style`**: No `<main className="...">` or raw styled HTML in route files.
  - **Strict Import Allowlist**: Route files may **only** import `@/ui/[module]/[name].ui`, `@/ui/[library]/*` (with zero `className`/`style`), `@/layouts/[category]/[name].layout`, and `@/features/[feature]/[feature].feature` — **never** deep-import `features/[feature]/components/**`.
- **F. Growing Module Slicing**: When a module outgrows one file, slice it into a named folder with one public entrypoint at the same path depth (`[name]/[name].util.ts`, `[name]/[name].hook.ts`) and semantic child files (`.rule.ts`, `.geometry.ts`, `.factory.ts`, `.mapper.ts`, `.parser.ts`, `.format.ts`, `.export.ts`, `.slice.ts`, `.selector.ts`, `.provider.ts`). Never use `helper.ts`, `common.ts`, or `index.ts`. See [references/module-slicing.md](references/module-slicing.md).

---

## 2. The No-Inline-`className` Rule & UI Reuse

Both `.component.tsx` views and Next.js `page.tsx`/`layout.tsx` files must contain **zero `className` and zero `style` attributes**. See [references/layers-and-nextjs-routes.md](references/layers-and-nextjs-routes.md) and [references/ui-reuse-and-promotion.md](references/ui-reuse-and-promotion.md) for side-by-side `❌ BAD` vs. `✅ GOOD` code.

- **Single Source of Truth for Visuals**: Never create duplicate UI primitives for different placements (e.g. separate HTTP badges for cards and dropdowns). Reuse one canonical `/ui/[module]/[name].ui.tsx` primitive with size/variant props backed by `/constants/[name].constant.ts`.
- **1:1 Nesting & 3-Level Promotion Scale**:
  - **Level 1** (1 parent only): `features/[feature]/components/[parent]/components/[child]/` (no sibling or external imports).
  - **Level 2** (≥2 components in 1 feature): `features/[feature]/components/[child]/` (or `features/[feature]/hooks|types|constants|utils/`).
  - **Level 3** (≥2 features / app-wide): Promote (move, never copy) to root `/ui/`, `/layouts/`, `/hooks/`, `/types/`, `/constants/`, or `/utils/`.

---

## 3. Code Hygiene, Type-Safety & Function Comments

Full code examples and patterns are in [references/type-safety-and-comments.md](references/type-safety-and-comments.md).

- **4A. Never declare `undefined`**: Use `T | null` with explicit `null` initializers. `?` is only allowed on outer `Props` interfaces.
- **4B–4C. Strict types**: No `any`, no `@ts-ignore`/`@ts-expect-error`, no `as` casts (use type guards in `.util.ts`), and no non-null assertions (`!`).
- **4D–4E. Hook boundary**: Resolve all optional props to concrete defaults inside `.hook.ts`; never spread `{...props}` to children.
- **4F–4G. Naming & constants**: Prefix booleans with `is`/`has`/`can`/`should`. Extract magic literals and class maps to `.constant.ts` (`SCREAMING_SNAKE_CASE`).
- **4H. Explicit async state**: `.service.ts` functions and store slices return `RequestState<T>` (`{ status: "idle" | "loading" | "success" | "error", data: T | null, error: string | null }`) and never throw past their boundary.
- **4I–4J. Clean interfaces**: Zero unused declarations. Name prop handlers as domain actions (`onDeleteUser(userId)`), never DOM events (`onClick(e)`).
- **4K–4L. Architectural boundaries**: Zero duplicate UI primitives (§2) and SSR + zero-`className` + strict imports on Next.js routes (§1E).
- **5. Lean Function Doc Block**: Every non-trivial exported function (never `.component.tsx` or `page.tsx` views) carries a max 5-line `what` / `param` / `return` comment block directly above the function declaration, omitting anything obvious from the name and types, and using **zero inline `//` comments on code lines inside function bodies**.
