# Growing Module Slicing Reference

Start with one focused file (`[name].component.tsx`, `[name].util.ts`, `[name].hook.ts`, or `[name].service.ts`). When a module outgrows ~150 lines or accumulates independently changing responsibilities, slice it into a named folder instead of letting a single file turn into a monolith.

## Table of Contents
1. [Same-Depth Public Entrypoint Invariant](#same-depth-public-entrypoint-invariant)
2. [Directory Tree Examples (Root, Feature & Component Scopes)](#directory-tree-examples-root-feature--component-scopes)
3. [Code Reference: Public Entrypoint + Focused Child Modules](#code-reference-public-entrypoint--focused-child-modules)

---

## Same-Depth Public Entrypoint Invariant

1. **One Explicit Entrypoint**: Keep a single public entrypoint named after the folder and layer (`components/[name]/[name].component.tsx`, `utils/[name]/[name].util.ts`, `hooks/[name]/[name].hook.ts`, `services/[name]/[name].service.ts`).
2. **Encapsulated Internals**: The entrypoint orchestrates or re-exports the public API. External consumers **only** import the entrypoint—never reach into internal child files inside the sliced folder.
3. **Max 1-Level Component Grouping**: For a complex parent component with 4+ private sub-components, place all private sub-components flat inside `components/[parent]/` (e.g. `orderSummaryHeader.component.tsx`, `orderRowActions.component.tsx`). Never nest `components/` inside `components/`. Extract `[parent].hook.ts` inside `components/[parent]/` only when the hook needs isolation or unit tests.
4. **Clear Domain Filenames (Zero Generic Names)**: Name internal child files in `camelCase` after their concrete domain responsibility (e.g. `csvExport.ts`, `pdfExport.ts`, `cardPayment.ts`, `rateLimitCheck.ts`). Never use `index.ts`, `helper.ts`, `common.ts`, or `part.ts`.
5. **Identical Rule at Root and Feature Scope**: Shared slices live under `[project]/services|hooks|utils/[name]/`; single-feature slices live under `features/[feature]/services|hooks|utils/[name]/`.

---

## Directory Tree Examples (Root, Feature & Component Scopes)

```text
# Root-scoped slices (shared by ≥2 features)
[project]/utils/requestPolicy/
├── requestPolicy.util.ts             # Public entrypoint (only file callers import)
├── checkAuthentication.ts
├── checkAuthorization.ts
└── checkRateLimit.ts

[project]/hooks/useSearch/
├── useSearch.hook.ts                 # Public entrypoint
├── filterMatchingItems.ts
└── groupSearchResults.ts

# Feature-scoped slices (used by 1 feature only)
features/orders/utils/orderExport/
├── orderExport.util.ts               # Public entrypoint
├── exportOrdersCsv.ts
└── exportOrdersPdf.ts

features/billing/services/payment/
├── payment.service.ts                # Public entrypoint
├── chargeCardPayment.ts
└── chargeWalletPayment.ts

# Component with 1-level private sub-components (NO nested components/ folder)
features/orders/components/orderSummary/
├── orderSummary.component.tsx        # Public entrypoint (matches folder name; only file callers import)
├── orderSummary.hook.ts              # Optional (extracted only if large or unit-tested in isolation)
├── orderSummaryHeader.component.tsx  # Private sub-component
├── orderSummaryRow.component.tsx     # Private sub-component
├── orderRowActions.component.tsx     # Private sub-component used by orderSummaryRow
└── orderSummaryTotals.component.tsx  # Private sub-component
```

---

## Code Reference: Public Entrypoint + Focused Child Modules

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
// /features/billing/services/payment/chargeWalletPayment.ts
import type { WalletPaymentInput, PaymentReceipt } from "../../types/payment.type";

export async function chargeWalletPayment(
  input: WalletPaymentInput
): Promise<PaymentReceipt> {
  const response = await fetch("/api/payments/wallet", {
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
