# Scaling, UI Reuse & Module Slicing

## 1. Zero UI Duplication Protocol (Scan → Evaluate → Reuse / Extend)

Never create duplicate UI primitives for different placements (`dropdownHttpBadge.ui.tsx`, `tableBadge.ui.tsx`). Every recurring visual element has **one canonical primitive** in `[project]/ui/[module]/`:

1. **Inventory**: Scan `[project]/ui/**`, `/layouts/**`, and `/constants/**` before adding a new primitive.
2. **Exact match**: Import and reuse the existing primitive directly.
3. **Partial match**: Extend the existing primitive and its variant/size props instead of copying it.

### Canonical Case Study: `HttpBadge`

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

## 2. The 3-Level Promotion Scale

Start code as local as possible. When a second caller needs it, **move** (never copy, never cross-import across features) one level up:

| Level | Scope & Usage | Canonical Location |
| :--- | :--- | :--- |
| **Level 1** | Private to **1 parent component** | Private function in `[parent].component.tsx`, or flat file inside `features/[feature]/components/[parent]/` |
| **Level 2** | Used by **≥2 components in 1 feature** | `features/[feature]/components/[child].component.tsx` (or `features/[feature]/services\|schemas\|hooks\|types\|constants\|utils/`) |
| **Level 3** | Used across **≥2 features or app-wide** | `[project]` root: `/ui/`, `/layouts/`, `/services/`, `/schemas/`, `/hooks/`, `/types/`, `/constants/`, `/utils/` |

- **Level 1 → Level 2**: When `calendarDropdown.component.tsx` inside `yearDashboard/` is needed by `monthDashboard`, move it up to `features/dashboard/components/calendarDropdown.component.tsx`.
- **Level 2 → Level 3**: When a feature hook, service, util, type, or UI element is needed by a second feature, move it to the matching `[project]` root folder and update imports in the same change.

---

## 3. Growing Module & Component Slicing (~150-Line Limit)

Start with one focused file (`[name].component.tsx`, `[name].util.ts`, `[name].hook.ts`, `[name].service.ts`). When it outgrows ~150 lines or accumulates independent responsibilities, slice it into a folder with **one public entrypoint matching the folder name**:

1. **Same-Depth Public Entrypoint**: External consumers **only** import `[name]/[name].<layer>.ts(x)`—never internal child files.
2. **Max 1-Level Component Grouping**: Place private sub-components flat inside `components/[parent]/`. Never nest `components/` inside `components/`. Extract `[parent].hook.ts` only if the hook needs isolation or unit tests.
3. **Domain Filenames**: Name internal child files in `camelCase` after their responsibility (`chargeCardPayment.ts`, `exportOrdersCsv.ts`). Never use `index.ts`, `helper.ts`, `common.ts`, or `part.ts`.

### Sliced Tree Examples

```text
# Root-scoped slices (≥2 features)
[project]/utils/requestPolicy/
├── requestPolicy.util.ts             # Public entrypoint
├── checkAuthentication.ts
└── checkRateLimit.ts

# Feature-scoped slices (1 feature)
features/billing/services/payment/
├── payment.service.ts                # Public entrypoint
├── chargeCardPayment.ts
└── chargeWalletPayment.ts

# Component group (max 1 level; NO nested components/ folder)
features/orders/components/orderSummary/
├── orderSummary.component.tsx        # Public entrypoint (matches folder name)
├── orderSummary.hook.ts              # Optional (extracted only if large or tested in isolation)
├── orderSummaryHeader.component.tsx  # Private sub-component
├── orderSummaryRow.component.tsx     # Private sub-component
└── orderRowActions.component.tsx     # Private sub-component used by orderSummaryRow
```

### Sliced Service Code Example

```ts
// /features/billing/services/payment/chargeCardPayment.ts
import type { CardPaymentInput, PaymentReceipt } from "../../types/payment.type";

export async function chargeCardPayment(
  input: CardPaymentInput
): Promise<PaymentReceipt> {
  const response = await fetch("/api/payments/card", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  return response.json();
}
```

```ts
// /features/billing/services/payment/payment.service.ts (Public Entrypoint)
import type { PaymentRequest, PaymentReceipt } from "../../types/payment.type";
import { chargeCardPayment } from "./chargeCardPayment";
import { chargeWalletPayment } from "./chargeWalletPayment";

export async function submitPayment(
  request: PaymentRequest
): Promise<PaymentReceipt> {
  if (request.method === "card") {
    return chargeCardPayment(request.payload);
  }
  return chargeWalletPayment(request.payload);
}
```
