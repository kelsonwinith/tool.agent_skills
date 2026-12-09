# Code Hygiene & Type-Safety Reference

## Code Hygiene & Type-Safety Rules (A–L)

### A. Never Declare `undefined` — Use `null` and `RequestState<T>`
`undefined` means "no explicit statement about why or when a value is missing." `null` is a deliberate, checkable absence.
- Replace `T | undefined` with `T | null` and initialize explicitly (`useState<User | null>(null)`).
- The `?` optional marker is **only** permitted on outer `Props` interfaces (meaning callers may omit the prop). Never use `?` on data models, configs, store slices, or internal types.

```ts
// /types/request.type.ts
export type RequestState<T> = {
  status: "idle" | "loading" | "success" | "error";
  data: T | null;
  error: string | null;
};
```

```ts
// ❌ BAD
let selectedId: string | undefined = undefined;
const [user, setUser] = useState<User | undefined>();
interface ServiceConfig {
  name?: string;
  timeoutMs?: number;
}

// ✅ GOOD
let selectedId: string | null = null;
const [user, setUser] = useState<User | null>(null);
interface ServiceConfig {
  name: string | null;
  timeoutMs: number;
}
```

### B. No `any`, No `@ts-ignore`, No `as` Casts
- Never use `any`; use `unknown` and narrow with a type guard in a `.util.ts`.
- Never suppress errors with `@ts-ignore` or `@ts-expect-error`.
- Never use `as any` or `as unknown as`.

### C. No Non-Null Assertion (`!`)
Handle the `null` branch explicitly instead of asserting `user!.name`.

```tsx
// ❌ BAD
const name = user!.name;

// ✅ GOOD
if (user === null) return null;
const name = user.name;
```

### D. Resolve Optional Props to Concrete Defaults in `.hook.ts`
`undefined` must never flow from a feature component into a `.ui.tsx` primitive.

```tsx
// ❌ BAD — view forwards optional prop untouched
<ParagraphText isBold={props.isBold}>{props.label}</ParagraphText>;

// ✅ GOOD — hook resolves defaults once
export function useUserCard({
  label,
  isBold = false,
  isDense = false,
}: UserCardProps) {
  return { label, isBold, isDense };
}
```

### E. Never Spread Parent Props (`{...props}`)
Pass explicit slices down to children so implementation fields never leak across boundaries.

### F. Boolean Names Use `is` / `has` / `can` / `should`
Use `isLoading`, `hasError`, `canSubmit`, `shouldWarn` — never bare nouns (`loading`, `error`).

### G. No Magic Values
Extract any repeated literal, threshold, or enum-to-style lookup map into a `.constant.ts` at the appropriate scope (root `/constants/` or `features/[feature]/constants/`).

### H. Model Async & Store State Explicitly (`RequestState<T>`)
Every `.service.ts` function (in `features/[feature]/services/` or root `/services/`) and store slice models `status: "idle" | "loading" | "success" | "error"` via `RequestState<T>` and **never throws past its boundary**.

```ts
// /features/users/services/user.service.ts
import type { RequestState } from "@/types/request.type";
import type { User } from "../types/user.type";

export async function fetchUsers(): Promise<RequestState<User[]>> {
  try {
    const response = await fetch("/api/users");
    if (!response.ok) {
      return { status: "error", data: null, error: `HTTP ${response.status}` };
    }
    const data: User[] = await response.json();
    return { status: "success", data, error: null };
  } catch (err) {
    const message = err instanceof Error ? err.message : "Unknown error";
    return { status: "error", data: null, error: message };
  }
}
```

### I. Zero Unused Declarations
Remove unused imports, parameters, variables, and types before finishing any file.

### J. Prop Handlers Are Domain Actions, Not DOM Events
Name handlers `onSave`, `onDeleteUser`, `onSelectMethod` (receiving plain domain values like `userId: string`), never `onClick` or `onSubmit` with `SyntheticEvent`. DOM event wiring stays inside `.hook.ts`.

### K. Zero UI Duplication
Keep one canonical primitive per visual concept in `/ui/**` (including source-installed library folders like `/ui/shadcn/*`); extend canonical primitives and their `.constant.ts` maps instead of creating duplicate components.

### L. Next.js Page & Router Boundary
Next.js pages/layouts are always SSR Server Components (no `'use client'`), have zero custom `className`, and only import `@/ui/[module]/[name].ui`, `@/ui/[library]/*` (with zero `className`/`style`), `.layout.tsx`, `[feature].feature.ts` (UI components), and `@/features/[feature]/services/*` or `@/services/*` (SSR server data loaders).
