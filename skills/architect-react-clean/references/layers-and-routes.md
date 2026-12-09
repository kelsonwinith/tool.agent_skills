# Core Architecture Layers & Route Composition

Every UI and code file belongs to one layer with strict responsibilities, naming conventions, and import boundaries. `[project]/` refers to your source root (`/` or `src/`).

## Table of Contents
1. [A. UI System & Installed Library Primitives (`/ui/[module]/[name].ui.tsx` & `/ui/[library]/*`)](#a-ui-system--installed-library-primitives-uimodulenameuitsx--uilibrary)
2. [B. Macro Layout & Spacing Containers (`/layouts/[name].layout.tsx`)](#b-macro-layout--spacing-containers-layoutsnamelayouttsx)
3. [C. App-Wide Shared Code (Root `/services`, `/hooks`, `/schemas`, `/types`, `/constants`, `/utils`)](#c-app-wide-shared-code-root-services-hooks-schemas-types-constants-utils)
4. [D. Feature Modules (`features/[feature]/`)](#d-feature-modules-featuresfeature)
5. [E. Page & Route Composition Shells (`pages/`, `routes/`)](#e-page--route-composition-shells-pages-routes)
6. [The No-Inline-`className` Rule (BAD vs. GOOD Reference Code)](#the-no-inline-classname-rule-bad-vs-good-reference-code)

---

## A. UI System & Installed Library Primitives (`/ui/[module]/[name].ui.tsx` & `/ui/[library]/*`)

Self-contained visual building blocks and surface widgets (`Card`, `Dialog`, `Sheet`, `Tabs`, `Badge`, `Button`, `Input`, `Text`) live exclusively under root `/ui/`—never under a root `/components/` directory and never in `/layouts/`:

- **Custom Project Primitives (`/ui/[module]/[name].ui.tsx`)**: Grouped by module (`button/`, `text/`, `input/`, `badge/`, `card/`, `dialog/`). 1 file per component holding its `Props` interface, local style maps, styling, and render (**named** export). Zero feature/business logic. **This layer (alongside `/ui/[library]/*` and `.layout.tsx`) is the only place where raw CSS/Tailwind classes live.**
- **Directly-Installed Library UI (`/ui/[library]/*`, e.g. `/ui/shadcn/*`)**: When using source-installed component libraries like **shadcn/ui**, configure `components.json` (`"aliases": { "ui": "@/ui/shadcn", "components": "@/ui" }`) so generated files land in `/ui/shadcn/[name].tsx` instead of creating a `/components/ui/` folder.
  - Feature `.component.tsx` views and page/route files may import `@/ui/[library]/*` directly **only when passing zero `className` or `style` props**. Whenever custom Tailwind classes, project-specific variants, or semantic presets are needed, wrap the library component inside `/ui/[module]/[name].ui.tsx`.
- **Context-Neutral & Reusable**: Primitives are placement-agnostic. Never create placement-bound variations like `dropdownHttpBadge.ui.tsx` or `tableBadge.ui.tsx`. Pass sizing, variants, or slot props so the same primitive serves cards, dropdowns, tables, and modals.

```tsx
// /ui/button/confirmButton.ui.tsx
import { Button } from "@/ui/shadcn/button";

export interface ConfirmButtonProps {
  label: string;
  onConfirm: () => void;
  isDestructive?: boolean;
}

export function ConfirmButton({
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

## B. Macro Layout & Spacing Containers (`/layouts/[name].layout.tsx`)

Flat directory of **macro structural shells** (`pageLayout.layout.tsx`, `dashboardShell.layout.tsx`, `twoColumnSplit.layout.tsx`) and **spacing/geometry primitives** (`stack.layout.tsx`, `inline.layout.tsx`, `grid.layout.tsx`).

- **Zero Surface Collision with `/ui/`**: Never put surface widgets (`Card`, `Dialog`, `Sheet`, `Drawer`, `Tabs`) in `/layouts/`—those belong in `/ui/`.
- **Spacing Primitives Eliminate `className` in Features**: Provide `Stack`, `Inline`, and `Grid` with typed `gap`/`align` props so feature `.component.tsx` files never need raw `className="flex gap-4"` just to space elements.
- **Single Responsibility**: 1 file per container (**named** export). Accepts `children` or named slot props. Zero domain logic, zero branding. Keep layout-only class maps inside the `.layout.tsx` file (or `/constants/layout.constant.ts` if shared across multiple layouts).

```tsx
// /layouts/pageLayout.layout.tsx
import type { ReactNode } from "react";

const PAGE_MAX_WIDTH_CLASS_MAP = {
  md: "max-w-4xl",
  lg: "max-w-6xl",
  full: "max-w-full",
} as const;

export interface PageLayoutProps {
  children: ReactNode;
  maxWidth?: "md" | "lg" | "full";
}

export function PageLayout({ children, maxWidth = "lg" }: PageLayoutProps) {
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

## C. App-Wide Shared Code (Root `/services`, `/hooks`, `/schemas`, `/types`, `/constants`, `/utils`)

Cross-feature and app-wide code lives at `[project]` root (`≥2 features` → root; `1 feature` → feature folder):

- **`/services/[name].service.ts`**: Shared HTTP clients, auth transport wrappers, or cross-feature data services (`apiClient.service.ts`, `session.service.ts`).
- **`/schemas/[name].schema.ts`**: Shared validation schemas (e.g., Zod) used across ≥2 features.
- **`/types/[name].type.ts`**: Shared data models and common unions (`user.type.ts`, `pagination.type.ts`).
- **`/constants/[name].constant.ts`**: App-wide configs, theme/style maps, route constants shared by ≥2 features or primitives.
- **`/hooks/[name].hook.ts`**: Hooks, store selectors, and effects reused by ≥2 features (`useMediaQuery.hook.ts`, `useDebouncedValue.hook.ts`).
- **`/utils/[name].util.ts`**: Pure, dependency-light helpers reused by ≥2 features (`formatDate.util.ts`, `slugify.util.ts`).
- **No Barrel Exports**: Always import root files by direct file path (`@/ui/button/confirmButton.ui`, `@/services/apiClient.service`, `@/utils/formatDate.util`), never via an `index.ts` barrel.
- **One-Way Imports**: Root files must **never** import from `features/`.

---

## D. Feature Modules (`features/[feature]/`)

Domain modules encapsulate single-feature components, services, schemas, hooks, types, constants, and utilities:

```text
features/[feature]/
├── [feature].feature.ts                      # Public feature UI entrypoint (named exports of public components only)
├── services/                                 # Feature API calls, queries & mutations
│   └── [name].service.ts                     # Shared across the feature; never lives inside components/
├── schemas/                                  # Feature validation schemas (forms, API payloads)
│   └── [name].schema.ts
├── components/
│   ├── [name].component.tsx                  # Default: single file (Props + optional private hook + JSX view)
│   └── [parent]/                             # Optional 1-level group (only if >~150 lines or 4+ private parts)
│       ├── [parent].component.tsx            # Public entrypoint for this group (matches folder name)
│       ├── [parent].hook.ts                  # Optional extracted hook if large or unit-tested in isolation
│       └── [subPart].component.tsx           # Flat private sub-component (no nested folders!)
├── hooks/                                    # Feature-wide hooks & store slices
├── types/                                    # Feature domain types (NOT component Props)
├── constants/                                # Feature-wide constants
└── utils/                                    # Feature-wide helpers
```

> **Tests:** Co-locate unit and component tests (`[name].test.ts`, `[name].test.tsx`) next to the file they test.

### Naming & Export Conventions
- **Filenames**: Always `camelCase` matching the module (`userCard.component.tsx`, `user.service.ts`, `user.schema.ts`).
- **Exports**: **Named exports everywhere** (`UserCard`, `useUserCard`, `UserCardProps`, `fetchUsers`).
  - Never use `index.ts`; expose public feature UI components exclusively via `[feature].feature.ts`.

---

## E. Page & Route Composition Shells (`pages/`, `routes/`)

Page and route entrypoints **must remain thin composition shells**:

1. **Composition Only (No Domain Logic)**:
   - Pages/routes assemble `layouts/`, `ui/`, and feature components imported from `[feature].feature.ts`.
   - Keep state, data fetching, and event handling inside feature `hooks/`, `services/`, and `.component.tsx` leaves.
2. **Zero Custom `className` or Inline `style`**:
   - Never write `<main className="p-6">`, `<div className="container mx-auto">`, or raw styled HTML tags inside page/route files. Compose using `layouts/` and `ui/`.
3. **Strict Import Allowlist**:
   - **UI & Shells**: `@/ui/[module]/[name].ui`, `@/ui/[library]/*` (passed with **zero** `className`/`style`), `@/layouts/[name].layout`, and `@/features/[feature]/[feature].feature`.
   - **Data, Schemas & Types**: `@/features/[feature]/services/[name].service`, `@/services/[name].service`, `@/features/[feature]/schemas/*`, `@/features/[feature]/types/*`, and `@/types/*`.
   - ❌ **Never deep-import inside `features/[feature]/components/**`**, `hooks/`, or `utils/`.

```ts
// /features/users/users.feature.ts (UI components only)
export { UserDirectory } from "./components/userDirectory.component";
export { UserInviteModal } from "./components/userInviteModal.component";
```

```tsx
// /pages/users.page.tsx (Thin composition shell — ZERO className)
import { PageLayout } from "@/layouts/pageLayout.layout";
import { HeadingText } from "@/ui/text/headingText.ui";
import { UserDirectory, UserInviteModal } from "@/features/users/users.feature";

export function UsersPage() {
  return (
    <PageLayout>
      <HeadingText>Team Members</HeadingText>
      <UserInviteModal />
      <UserDirectory />
    </PageLayout>
  );
}
```

---

## The No-Inline-`className` Rule (BAD vs. GOOD Reference Code)

### ❌ BAD — Inline `className` in Feature Component & Styled Page

```tsx
// ❌ BAD Feature Component: raw HTML tags and custom className
export function UserCard({ user, onDelete }: UserCardProps) {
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
// ❌ BAD Page: custom className + deep feature component import
import { UserCard } from "@/features/users/components/userCard.component";

export function UsersPage() {
  return (
    <main className="mx-auto flex max-w-5xl flex-col gap-6 p-8">
      <h1 className="text-2xl font-bold tracking-tight">Users</h1>
      <UserCard />
    </main>
  );
}
```

### ✅ GOOD — Single-File `.component.tsx` Composing `ui/*` & `layouts/*`

```ts
// /features/users/types/user.type.ts
export interface User {
  id: string;
  name: string;
  role: string;
}
```

```tsx
// /features/users/components/userCard.component.tsx
import { useState } from "react";
import type { User } from "../types/user.type";
import { SurfaceCard } from "@/ui/card/surfaceCard.ui";
import { DimmedText } from "@/ui/text/dimmedText.ui";
import { ParagraphText } from "@/ui/text/paragraphText.ui";
import { ConfirmButton } from "@/ui/button/confirmButton.ui";
import { Stack } from "@/layouts/stack.layout";

// 1. Props (inline, not in features/users/types/)
export interface UserCardProps {
  user: User;
  isBold?: boolean;
  onDeleteUser: (userId: string) => void;
}

// 2. Private View-Model Hook (omit if component has no state/handlers)
function useUserCard({ user, isBold = true, onDeleteUser }: UserCardProps) {
  const [isDeleting, setIsDeleting] = useState(false);

  const handleDelete = () => {
    setIsDeleting(true);
    onDeleteUser(user.id);
  };

  return {
    role: user.role,
    name: user.name,
    isBold,
    isDeleting,
    handleDelete,
  };
}

// 3. Pure JSX View (named export, zero inline className)
export function UserCard(props: UserCardProps) {
  const { role, name, isBold, isDeleting, handleDelete } = useUserCard(props);

  return (
    <SurfaceCard>
      <Stack gap="sm">
        <DimmedText>{role}</DimmedText>
        <ParagraphText isBold={isBold}>{name}</ParagraphText>
        <ConfirmButton
          label={isDeleting ? "Deleting..." : "Delete"}
          isDestructive
          onConfirm={handleDelete}
        />
      </Stack>
    </SurfaceCard>
  );
}
```
