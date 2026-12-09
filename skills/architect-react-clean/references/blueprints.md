# Layer Blueprints & BAD vs. GOOD Examples

Concrete code patterns for each layer in `SKILL.md`. All modules use `camelCase` filenames and **named exports** (never `index.ts`).

---

## 1. UI Primitive (`/ui/[module]/[name].ui.tsx`)

Wraps installed library primitives (`@/ui/shadcn/*`) or defines custom styled primitives. This is where Tailwind/CSS classes live.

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

## 2. Macro Shells & Spacing Primitives (`/layouts/[name].layout.tsx`)

Flat directory of page shells (`PageLayout`) and spacing/geometry primitives (`Stack`, `Inline`, `Grid`) so features and pages never need inline `className` for layout spacing.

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

```tsx
// /layouts/stack.layout.tsx
import type { ReactNode } from "react";

const STACK_GAP_CLASS_MAP = {
  xs: "gap-1",
  sm: "gap-2",
  md: "gap-4",
  lg: "gap-6",
} as const;

export interface StackProps {
  children: ReactNode;
  gap?: "xs" | "sm" | "md" | "lg";
}

export function Stack({ children, gap = "md" }: StackProps) {
  return <div className={`flex flex-col ${STACK_GAP_CLASS_MAP[gap]}`}>{children}</div>;
}
```

---

## 3. Feature Entrypoint & Page Composition (`/features/[feature]/` & `/pages/`)

Pages compose `layouts/`, `ui/`, and `[feature].feature.ts` with zero `className` and zero deep component imports.

```ts
// /features/users/users.feature.ts (public UI components only)
export { UserDirectory } from "./components/userDirectory.component";
export { UserInviteModal } from "./components/userInviteModal.component";
```

```tsx
// /pages/users.page.tsx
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

## 4. The No-Inline-`className` Rule (BAD vs. GOOD)

### ❌ BAD — Inline `className` in Feature Component & Deep Import in Page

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
// /features/users/types/user.type.ts (domain types only)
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

// 1. Inline Props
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
