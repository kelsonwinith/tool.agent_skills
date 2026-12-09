# UI Primitive Reuse, Root vs. Feature Placement & Promotion Scale

## Table of Contents
1. [Shared Code Lives at the Project Root (Never Inside a Feature)](#shared-code-lives-at-the-project-root-never-inside-a-feature)
2. [Zero UI Duplication Protocol (Scan → Evaluate → Reuse / Update)](#zero-ui-duplication-protocol-scan--evaluate--reuse--update)
3. [Canonical Case Study: Shared HTTP Method Badge](#canonical-case-study-shared-http-method-badge)
4. [Sub-Component Nesting Invariant & 3-Level Promotion Scale](#sub-component-nesting-invariant--3-level-promotion-scale)

---

## Shared Code Lives at the Project Root (Never Inside a Feature)

If a `.service.ts`, `.schema.ts`, `.type.ts`, `.constant.ts`, `.hook.ts`, `.util.ts`, `.layout.tsx`, or `.ui.tsx` is shared across features — or is genuinely app-wide — it belongs at `[project]` root (`/` or `src/`), never inside `features/[feature]/`. A feature may only own code that no other feature needs.

| Shared Element | Root Location | Consumer Rule |
| :--- | :--- | :--- |
| Visual primitive or surface widget (`Card`, `Dialog`, `Badge`, `Button`) | `[project]/ui/[module]/[name].ui.tsx` | Always global (never inside `features/` or `layouts/`) |
| Installed source UI library (e.g. shadcn) | `[project]/ui/[library]/[name].tsx` | Always global under `ui/` (imported with zero `className`) |
| Macro shell & spacing primitive (`PageLayout`, `Stack`, `Inline`, `Grid`) | `[project]/layouts/[name].layout.tsx` | Always global (structural geometry only) |
| Shared API client / transport service | `[project]/services/[name].service.ts` | ≥2 features / app-wide |
| Shared validation schema | `[project]/schemas/[name].schema.ts` | ≥2 features / app-wide |
| Hook (state, selectors, effects) | `[project]/hooks/[name].hook.ts` | ≥2 features / app-wide |
| Shared type / interface / union | `[project]/types/[name].type.ts` | ≥2 features / app-wide |
| Shared constant / config / style map | `[project]/constants/[name].constant.ts` | ≥2 features / primitives (primitive-only maps stay in `ui/`) |
| Shared pure helper | `[project]/utils/[name].util.ts` | ≥2 features / app-wide |

### Core Invariants
- **A `.ui.tsx` or `.layout.tsx` never lives under a feature.** Features compose primitives and shells; they do not own them.
- **Surface widgets (`Card`, `Dialog`, `Sheet`, `Tabs`) always live in `/ui/`, never `/layouts/`.** `/layouts/` is strictly for macro page/shell geometry and spacing primitives (`Stack`, `Inline`, `Grid`).
- **Services live in `features/[feature]/services/` (or root `/services/`), never inside `components/`.**
- **Import direction is strictly one-way (`features/` → root, never root → `features/`).** If a shared root file needs feature data, pass it via parameters or props.
- **Root files import siblings by direct path** (`@/utils/formatDate.util`, `@/types/user.type`), never through an `index.ts` barrel.

---

## Zero UI Duplication Protocol (Scan → Evaluate → Reuse / Update)

A frequent architectural failure is recreating duplicate UI components for the same visual concept across different placements — for example, building an HTTP method badge for an endpoint detail card, a second HTTP badge for a dropdown selector, and a third inside an API log table.

Every recurring visual element must have **exactly one canonical UI primitive** in `[project]/ui/[module]/` (or `[project]/ui/[library]/`).

1. **Inventory**: Check `[project]/ui/**`, `/layouts/**`, and `/constants/**` for existing primitives before adding a `.ui.tsx` or feature sub-component that renders badges, tags, cards, buttons, inputs, or indicators.
2. **Placement & Extension**:
   - **Exact match**: Import and reuse the existing canonical primitive directly.
   - **Partial match** (e.g. `httpBadge.ui.tsx` exists with `GET`/`POST`, but now needs `PUT`/`PATCH`/`DELETE` or `size="sm"` for a dropdown):
     - ❌ **NEVER** create a placement-specific duplicate (`dropdownHttpBadge.ui.tsx`, `endpointBadge.ui.tsx`, or inline markup).
     - ✅ **Extend** the canonical primitive and its `.constant.ts` map with the new variants or sizes.

---

## Canonical Case Study: Shared HTTP Method Badge

Instead of duplicating badges across dropdowns and detail cards, define one shared primitive with its style map colocated inside `/ui/badge/httpBadge.ui.tsx`:

```tsx
// /ui/badge/httpBadge.ui.tsx
export const HTTP_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE"] as const;
export type HttpMethod = (typeof HTTP_METHODS)[number];

const HTTP_METHOD_STYLE_MAP: Record<
  HttpMethod,
  { bg: string; text: string; border: string }
> = {
  GET: { bg: "bg-blue-500/10", text: "text-blue-500", border: "border-blue-500/20" },
  POST: { bg: "bg-green-500/10", text: "text-green-500", border: "border-green-500/20" },
  PUT: { bg: "bg-amber-500/10", text: "text-amber-500", border: "border-amber-500/20" },
  PATCH: { bg: "bg-orange-500/10", text: "text-orange-500", border: "border-orange-500/20" },
  DELETE: { bg: "bg-red-500/10", text: "text-red-500", border: "border-red-500/20" },
};

const HTTP_BADGE_SIZE_MAP = {
  sm: "px-1.5 py-0.5 text-[10px]",
  md: "px-2 py-1 text-xs",
} as const;

export interface HttpBadgeProps {
  method: HttpMethod;
  size?: "sm" | "md";
}

export function HttpBadge({ method, size = "md" }: HttpBadgeProps) {
  const styles = HTTP_METHOD_STYLE_MAP[method];
  return (
    <span
      className={`inline-flex items-center rounded border font-mono font-semibold ${styles.bg} ${styles.text} ${styles.border} ${HTTP_BADGE_SIZE_MAP[size]}`}
    >
      {method}
    </span>
  );
}
```

Both features reuse the exact same primitive:

```tsx
// /features/apiDocs/components/endpointCard.component.tsx
import { SurfaceCard } from "@/ui/card/surfaceCard.ui";
import { HttpBadge, type HttpMethod } from "@/ui/badge/httpBadge.ui";
import { CodeText } from "@/ui/text/codeText.ui";

export interface EndpointCardProps {
  method: HttpMethod;
  path: string;
}

export function EndpointCard({ method, path }: EndpointCardProps) {
  return (
    <SurfaceCard>
      <HttpBadge method={method} />
      <CodeText>{path}</CodeText>
    </SurfaceCard>
  );
}
```

```tsx
// /features/apiTester/components/methodDropdown/methodOption.component.tsx
import { HttpBadge, type HttpMethod } from "@/ui/badge/httpBadge.ui";
import { ParagraphText } from "@/ui/text/paragraphText.ui";

export interface MethodOptionProps {
  method: HttpMethod;
  label: string;
}

export function MethodOption({ method, label }: MethodOptionProps) {
  return (
    <>
      <HttpBadge method={method} size="sm" />
      <ParagraphText>{label}</ParagraphText>
    </>
  );
}
```

---

## Sub-Component Nesting Invariant & 3-Level Promotion Scale

### A. Strict Nesting Invariant (Max 1-Level Grouping)
Private sub-components (`features/[feature]/components/[parent]/[subPart].component.tsx`, or private functions inside `[parent].component.tsx`) are **only** allowed if used exclusively inside `[parent]`. External callers may only import `features/[feature]/components/[parent]/[parent].component.tsx`. Never nest `components/` inside `components/` or deep-import into another parent's private files.

### B. The 3-Level Promotion Scale

| Level | Scope & Usage | Canonical Location |
| :--- | :--- | :--- |
| **Level 1** | Private to **1 parent component** | Private function in `[parent].component.tsx`, or flat file inside `features/[feature]/components/[parent]/` |
| **Level 2** | Used by **≥2 components in the same feature** | `features/[feature]/components/[child].component.tsx` (or `features/[feature]/services\|schemas\|hooks\|types\|constants\|utils/`) |
| **Level 3** | Used across **≥2 features or app-wide** | `[project]` root: `/ui/`, `/layouts/`, `/services/`, `/schemas/`, `/hooks/`, `/types/`, `/constants/`, `/utils/` |

- **Promoting Level 1 → Level 2**: As soon as a Level-1 child (`calendarDropdown.component.tsx` inside `yearDashboard/`) is also needed by `monthDashboard` in the same feature, move it up to `features/dashboard/components/calendarDropdown.component.tsx`.
- **Promoting Level 2 → Level 3**: As soon as a feature-scoped service, hook, util, type, constant, or UI element is needed by a second feature, **move** (never copy) it to the matching project root folder and update all imports in the same change.
