# Growing Module Slicing Reference

Start with one focused file (`[name].util.ts`, `[name].hook.ts`, or `[name].service.ts`). When a module outgrows ~150 lines or accumulates independently changing responsibilities, slice it into a named folder instead of letting a single file turn into a monolith.

## Table of Contents
1. [Same-Depth Public Entrypoint Invariant](#same-depth-public-entrypoint-invariant)
2. [Directory Tree Examples (Root & Feature Scopes)](#directory-tree-examples-root--feature-scopes)
3. [Code Reference: Public Entrypoint + Focused Child Modules](#code-reference-public-entrypoint--focused-child-modules)

---

## Same-Depth Public Entrypoint Invariant

1. **One Explicit Entrypoint**: Keep a single public entrypoint named after the folder and layer (`utils/[name]/[name].util.ts`, `hooks/[name]/[name].hook.ts`, `services/[name]/[name].service.ts`).
2. **Encapsulated Internals**: The entrypoint orchestrates or re-exports the public API. External consumers **only** import the entrypoint—never reach into internal child files inside the sliced folder.
3. **Clear Domain Filenames (Zero Generic Names)**: Name internal child files in `camelCase` after their concrete domain responsibility (e.g. `csvExport.ts`, `pdfExport.ts`, `cardPayment.ts`, `rateLimitCheck.ts`). Never use `index.ts`, `helper.ts`, `common.ts`, or `part.ts`.
4. **Identical Rule at Root and Feature Scope**: Shared slices live under `[project]/services|hooks|utils/[name]/`; single-feature slices live under `features/[feature]/services|hooks|utils/[name]/`.

---

## Directory Tree Examples (Root & Feature Scopes)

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
├── payment.service.ts                # Public entrypoint returning RequestState<PaymentReceipt>
├── chargeCardPayment.ts
└── chargeWalletPayment.ts

# Component with Level-1 private sub-components
features/orders/components/orderSummary/
├── orderSummary.component.tsx        # Parent component view
├── orderSummary.hook.ts
├── orderSummary.type.ts
└── components/                       # Level-1 private sub-components (imported ONLY by orderSummary)
    ├── orderLine/
    │   ├── orderLine.component.tsx
    │   ├── orderLine.hook.ts
    │   └── orderLine.type.ts
    └── totalsPanel/
        ├── totalsPanel.component.tsx
        ├── totalsPanel.hook.ts
        └── totalsPanel.type.ts
```

---

## Code Reference: Public Entrypoint + Focused Child Modules

```ts
// /features/billing/services/payment/chargeCardPayment.ts
import type { RequestState } from "@/types/request.type";
import type { CardPaymentInput, PaymentReceipt } from "../../types/payment.type";

export async function chargeCardPayment(
  input: CardPaymentInput
): Promise<RequestState<PaymentReceipt>> {
  try {
    const response = await fetch("/api/payments/card", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(input),
    });
    if (!response.ok) {
      return { status: "error", data: null, error: `HTTP ${response.status}` };
    }
    const data: PaymentReceipt = await response.json();
    return { status: "success", data, error: null };
  } catch (err) {
    const message = err instanceof Error ? err.message : "Unknown error";
    return { status: "error", data: null, error: message };
  }
}
```

```ts
// /features/billing/services/payment/chargeWalletPayment.ts
import type { RequestState } from "@/types/request.type";
import type { WalletPaymentInput, PaymentReceipt } from "../../types/payment.type";

export async function chargeWalletPayment(
  input: WalletPaymentInput
): Promise<RequestState<PaymentReceipt>> {
  try {
    const response = await fetch("/api/payments/wallet", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(input),
    });
    if (!response.ok) {
      return { status: "error", data: null, error: `HTTP ${response.status}` };
    }
    const data: PaymentReceipt = await response.json();
    return { status: "success", data, error: null };
  } catch (err) {
    const message = err instanceof Error ? err.message : "Unknown error";
    return { status: "error", data: null, error: message };
  }
}
```

```ts
// /features/billing/services/payment/payment.service.ts (Public Entrypoint)
import type { RequestState } from "@/types/request.type";
import type { PaymentRequest, PaymentReceipt } from "../../types/payment.type";
import { chargeCardPayment } from "./chargeCardPayment";
import { chargeWalletPayment } from "./chargeWalletPayment";

export async function submitPayment(
  request: PaymentRequest
): Promise<RequestState<PaymentReceipt>> {
  if (request.method === "card") {
    return chargeCardPayment(request.payload);
  }
  return chargeWalletPayment(request.payload);
}
```
