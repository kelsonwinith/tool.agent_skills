# Core Architecture Layers & Next.js SSR Routes

Every UI and code file belongs to one layer with strict responsibilities, naming conventions, and import boundaries.

## Table of Contents
1. [A. UI System & Installed Library Primitives (`/ui/[module]/[name].ui.tsx` & `/ui/[library]/*`)](#a-ui-system--installed-library-primitives-uimodulenameuitsx--uilibrary)
2. [B. Macro Layout Containers (`/layouts/[category]/[name].layout.tsx`)](#b-macro-layout-containers-layoutscategorynamelayouttsx)
3. [C. App-Wide Shared Code (Root `/services`, `/hooks`, `/types`, `/constants`, `/utils`)](#c-app-wide-shared-code-root-services-hooks-types-constants-utils)
4. [D. Feature Modules (`features/[feature]/`)](#d-feature-modules-featuresfeature)
5. [E. Next.js Page & Router Components (`app/**/page.tsx`, `app/**/layout.tsx`, `pages/**`)](#e-nextjs-page--router-components-apppagetsx-applayouttsx-pages)
6. [The No-Inline-`className` Rule (BAD vs. GOOD Reference Code)](#the-no-inline-classname-rule-bad-vs-good-reference-code)

---

## A. UI System & Installed Library Primitives (`/ui/[module]/[name].ui.tsx` & `/ui/[library]/*`)

Self-contained visual building blocks and surface widgets (`Card`, `Dialog`, `Sheet`, `Tabs`, `Badge`, `Button`, `Input`, `Text`) live exclusively under root `/ui/`—never under a root `/components/` directory and never in `/layouts/`:

- **Custom Project Primitives (`/ui/[module]/[name].ui.tsx`)**: Grouped by module (`button/`, `text/`, `input/`, `badge/`, `card/`, `dialog/`). Exactly 1 file per component holding its `Props` interface, styling, and render (`default` export). Zero feature/business logic. **This layer (alongside `/ui/[library]/*` and `.layout.tsx`) is the only place where raw CSS/Tailwind classes live.**
- **Directly-Installed Library UI (`/ui/[library]/*`, e.g. `/ui/shadcn/*`)**: When using source-installed component libraries like **shadcn/ui**, configure `components.json` (`"aliases": { "ui": "@/ui/shadcn", "components": "@/ui" }`) so generated files land in `/ui/shadcn/[name].tsx` instead of creating a `/components/ui/` folder.
  - Feature `.component.tsx` views and Next.js routes may import `@/ui/[library]/*` directly **only when passing zero `className` or `style` props**. Whenever custom Tailwind classes, project-specific variants, or semantic presets are needed, wrap the library component inside `/ui/[module]/[name].ui.tsx`.
- **Context-Neutral & Reusable**: Primitives are placement-agnostic. Never create placement-bound variations like `dropdownHttpBadge.ui.tsx` or `tableBadge.ui.tsx`. Pass sizing, variants, or slot props so the same primitive serves cards, dropdowns, tables, and modals.
- **Server-Renderable by Default**: Omit `'use client'` unless the primitive itself directly requires browser APIs that cannot be lifted to the caller.

```tsx
// /ui/button/confirmButton.ui.tsx
import { Button } from "@/ui/shadcn/button";

export interface ConfirmButtonProps {
  label: string;
  onConfirm: () => void;
  isDestructive?: boolean;
}

export default function ConfirmButton({
  label,
  onConfirm,
  isDestructive = false,
}: ConfirmButtonProps) {
  return (
    <Button
      variant={isDestructive ? "destructive" : "default"}
      size="sm"
      onClick={onConfirm}
    >
      {label}
    </Button>
  );
}
```

---

## B. Macro Layout Containers (`/layouts/[category]/[name].layout.tsx`)

Pure **macro structural shells** managing page frames, app shells, split panes, and multi-column section grids.

- **Macro Shells Only (Zero Surface Collision with `/ui/`)**: Categorize strictly by structural skeleton (`page/`, `shell/`, `section/`, `split/`, `grid/`). Never put surface widgets (`Card`, `Dialog`, `Sheet`, `Drawer`, `Tabs`) in `/layouts/`—those belong in `/ui/`. Never place layout files flat in `/layouts/`.
- **Single Responsibility**: Exactly 1 file per container. Accepts `children` or named slot props. Zero domain logic, zero branding.
- **No Magic Values**: Variant-to-class lookup maps live in `/constants/layout.constant.ts`, never inline inside `.layout.tsx`.

```ts
// /constants/layout.constant.ts
export const PAGE_MAX_WIDTH_CLASS_MAP = {
  md: "max-w-4xl",
  lg: "max-w-6xl",
  full: "max-w-full",
} as const;
```

```tsx
// /layouts/page/pageLayout.layout.tsx
import type { ReactNode } from "react";
import { PAGE_MAX_WIDTH_CLASS_MAP } from "@/constants/layout.constant";

export interface PageLayoutProps {
  children: ReactNode;
  maxWidth?: "md" | "lg" | "full";
}

export default function PageLayout({
  children,
  maxWidth = "lg",
}: PageLayoutProps) {
  return (
    <main
      className={`mx-auto flex w-full flex-col gap-6 px-6 py-8 ${PAGE_MAX_WIDTH_CLASS_MAP[maxWidth]}`}
    >
      {children}
    </main>
  );
}
```

---

## C. App-Wide Shared Code (Root `/services`, `/hooks`, `/types`, `/constants`, `/utils`)

Cross-feature and app-wide code lives at the project root (`≥2 features` → root; `1 feature` → feature folder):

- **`/services/[name].service.ts`**: Shared HTTP clients, auth transport wrappers, or cross-feature data services returning `RequestState<T>` (`apiClient.service.ts`, `session.service.ts`).
- **`/types/[name].type.ts`**: Shared data models, `RequestState<T>`, common unions (`user.type.ts`, `request.type.ts`).
- **`/constants/[name].constant.ts`**: Static configs, theme/style maps, route constants (`httpBadge.constant.ts`, `layout.constant.ts`).
- **`/hooks/[name].hook.ts`**: Hooks, store selectors, and effects reused by ≥2 features (`useMediaQuery.hook.ts`, `useDebouncedValue.hook.ts`).
- **`/utils/[name].util.ts`**: Pure, dependency-light helpers reused by ≥2 features (`formatDate.util.ts`, `slugify.util.ts`).
- **No Barrel Exports**: Always import root files by direct file path (`@/ui/button/confirmButton.ui`, `@/services/apiClient.service`, `@/utils/formatDate.util`), never via an `index.ts` barrel.
- **One-Way Imports**: Root files must **never** import from `features/`.

---

## D. Feature Modules (`features/[feature]/`)

Domain modules encapsulate single-feature components, services, hooks, types, constants, and utilities:

```text
features/[feature]/
├── [feature].feature.ts                      # Public feature UI entrypoint (exports components only)
├── services/                                 # Feature API calls, SSR data loaders & Server Actions
│   └── [name].service.ts                     # Returns Promise<RequestState<T>>; never lives inside components/
├── components/
│   └── [component_name]/                     # 1 folder per component
│       ├── [component_name].component.tsx    # Pure JSX view (default export, ZERO inline className)
│       ├── [component_name].hook.ts          # State, hooks, store selectors, resolved defaults, handlers
│       ├── [component_name].type.ts          # Props & component-specific types
│       ├── [component_name].constant.ts      # Static constants & labels (optional)
│       └── [component_name].util.ts          # Pure calculation helpers (optional)
├── hooks/                                    # Feature-wide hooks & store slices
├── types/                                    # Feature domain types
├── constants/                                # Feature-wide constants
└── utils/                                    # Feature-wide helpers
```

### Naming & Export Conventions
- **Filenames**: Always `camelCase` matching the module (`userCard.component.tsx`, `userCard.hook.ts`, `user.service.ts`).
- **Exports**:
  - `.component.tsx`, `.ui.tsx`, `.layout.tsx`: `default` export (`PascalCase`, e.g. `UserCard`).
  - `.hook.ts`, `.type.ts`, `.constant.ts`, `.util.ts`, `.service.ts`, `[feature].feature.ts`: named exports (`useUserCard`, `UserCardProps`, `fetchUsers`).
  - Never use `index.ts`; expose public feature UI components exclusively via `[feature].feature.ts`.

### `'use client'` & `'use server'` Placement
- **Next.js `page.tsx` and `layout.tsx`**: Always Server-Side Rendered (Server Components) — **never** add `'use client'`.
- **`.ui.tsx` & `.layout.tsx`**: Server-renderable by default; only add `'use client'` if browser APIs cannot be lifted to the caller.
- **`.component.tsx`**: Add `'use client'` at the top of the file whenever its paired `.hook.ts` uses React state, effects, or browser APIs.
- **`.hook.ts`, `.util.ts`, `.type.ts`, `.constant.ts`**: Never add `'use client'` or `'use server'`.
- **`.service.ts`**: Lives in `features/[feature]/services/` (or root `services/`). Add `'use server'` only when exposing a Next.js Server Action invoked directly from client code; keep SSR data loaders server-clean so `app/**/page.tsx` can `await` them without bundling client boundaries.

---

## E. Next.js Page & Router Components (`app/**/page.tsx`, `app/**/layout.tsx`, `pages/**`)

Next.js route entrypoints (`page.tsx`, `layout.tsx`, `loading.tsx`, `not-found.tsx`, and Pages Router files) **must be Server-Side Rendered (SSR) composition shells**:

1. **Always Server-Side Rendered (Server Component — NEVER `'use client'`)**:
   - Never place `'use client'` on `app/**/page.tsx` or `app/**/layout.tsx`. Keeping routes on the server preserves SSR HTML rendering, `async` server data fetching, Next.js `metadata` / `generateMetadata`, and lean client bundles.
   - Client interactivity (`useState`, `useEffect`, DOM handlers) stays inside feature `.component.tsx` + `.hook.ts` leaves imported via `[feature].feature.ts`.
2. **Zero Custom `className` or Inline `style`**:
   - Never write `<main className="p-6">`, `<div className="container mx-auto">`, or raw styled HTML tags inside `page.tsx` or `layout.tsx`.
3. **Strict Import Allowlist (Clean Client/Server Split)**:
   - **UI & Shells**: `@/ui/[module]/[name].ui`, `@/ui/[library]/*` (passed with **zero** `className`/`style`), `@/layouts/[category]/[name].layout`, and `@/features/[feature]/[feature].feature` (UI components only).
   - **SSR Data Fetching & Types**: `@/features/[feature]/services/[name].service`, `@/services/[name].service`, `@/features/[feature]/types/*`, and `@/types/*`. Keeping server services separate from `[feature].feature.ts` ensures SSR pages can fetch server data without pulling `'use client'` modules into server-only dependency graphs (or vice versa).
   - ❌ **Never deep-import inside `features/[feature]/components/**`**, `hooks/`, or `utils/`.

```ts
// /features/users/users.feature.ts (UI components only — safe for client/server boundary)
export { default as UserDirectory } from "./components/userDirectory/userDirectory.component";
export { default as UserInviteModal } from "./components/userInviteModal/userInviteModal.component";
```

```tsx
// /app/users/page.tsx (SSR Server Component — NO "use client", ZERO className)
import PageLayout from "@/layouts/page/pageLayout.layout";
import HeadingText from "@/ui/text/headingText.ui";
import { fetchUsers } from "@/features/users/services/user.service";
import { UserDirectory, UserInviteModal } from "@/features/users/users.feature";

export default async function UsersPage() {
  const initialUsers = await fetchUsers();

  return (
    <PageLayout>
      <HeadingText>Team Members</HeadingText>
      <UserInviteModal />
      <UserDirectory initialUsers={initialUsers} />
    </PageLayout>
  );
}
```

---

## The No-Inline-`className` Rule (BAD vs. GOOD Reference Code)

### ❌ BAD — Inline `className` in Feature Component & Client/Styled Next.js Page

```tsx
// ❌ BAD Feature Component: raw HTML tags and custom className
export default function UserCard({ user, onDelete }: UserCardProps) {
  return (
    <div className="flex flex-col gap-2 rounded-lg border bg-card p-4">
      <p className="text-sm font-medium text-gray-500">{user.role}</p>
      <h3 className="text-lg font-bold text-gray-900">{user.name}</h3>
      <button
        className="rounded bg-red-600 px-3 py-1.5 text-xs text-white"
        onClick={onDelete}
      >
        Delete
      </button>
    </div>
  );
}
```

```tsx
// ❌ BAD Next.js Page (app/users/page.tsx): "use client" on page + custom className + deep feature import
"use client";
import UserCard from "@/features/users/components/userCard/userCard.component";

export default function UsersPage() {
  return (
    <main className="mx-auto flex max-w-5xl flex-col gap-6 p-8">
      <h1 className="text-2xl font-bold tracking-tight">Users</h1>
      <UserCard />
    </main>
  );
}
```

### ✅ GOOD — Composing `ui/*`, `layouts/*`, `services/*`, and `[feature].feature.ts`

```ts
// /features/users/types/user.type.ts
export interface User {
  id: string;
  name: string;
  role: string;
}
```

```ts
// /features/users/components/userCard/userCard.type.ts
import type { User } from "../../types/user.type";

export interface UserCardProps {
  user: User;
  isBold?: boolean;
  onDeleteUser: (userId: string) => void;
}
```

```ts
// /features/users/components/userCard/userCard.hook.ts
import type { UserCardProps } from "./userCard.type";

export function useUserCard({
  user,
  isBold = true,
  onDeleteUser,
}: UserCardProps) {
  const handleDelete = () => {
    onDeleteUser(user.id);
  };

  return {
    role: user.role,
    name: user.name,
    isBold,
    handleDelete,
  };
}
```

```tsx
// /features/users/components/userCard/userCard.component.tsx
"use client";
import type { UserCardProps } from "./userCard.type";
import { useUserCard } from "./userCard.hook";
import SurfaceCard from "@/ui/card/surfaceCard.ui";
import DimmedText from "@/ui/text/dimmedText.ui";
import ParagraphText from "@/ui/text/paragraphText.ui";
import ConfirmButton from "@/ui/button/confirmButton.ui";

export default function UserCard(props: UserCardProps) {
  const { role, name, isBold, handleDelete } = useUserCard(props);
  return (
    <SurfaceCard>
      <DimmedText>{role}</DimmedText>
      <ParagraphText isBold={isBold}>{name}</ParagraphText>
      <ConfirmButton label="Delete" isDestructive onConfirm={handleDelete} />
    </SurfaceCard>
  );
}
```
