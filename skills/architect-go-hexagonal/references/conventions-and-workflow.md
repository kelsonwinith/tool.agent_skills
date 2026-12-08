# Go Hexagonal Conventions, Module Build Workflow & Testing Patterns

> **Import Path Adaptation**: Examples below use `example.com/app`. Always read `module <go-module>` from the project's `go.mod` and substitute that real module path in every import.

## Table of Contents

1. [Universal Code Formatting & Naming Conventions](#1-universal-code-formatting--naming-conventions)
   - [Six-Section File Banners](#11-six-section-file-banners)
   - [Explicit Import Aliasing & 3-Block Grouping](#12-explicit-import-aliasing--3-block-grouping)
   - [Identifier, Variable, and Receiver Naming](#13-identifier-variable-and-receiver-naming)
2. [Step-by-Step Workflow: Building a Module or Feature](#2-step-by-step-workflow-building-a-module-or-feature)
3. [Testing Patterns (Domain, Use Cases & Fiber Handlers)](#3-testing-patterns-domain-use-cases--fiber-handlers)

---

## 1. Universal Code Formatting & Naming Conventions

Every Go file follows consistent structural conventions so readers and tools can locate declarations immediately without scanning unstructured code.

### 1.1 Six-Section File Banners

Divide every Go file into labeled banner sections using this exact 3-line header (`76` `=` characters after `// `):

```go
// ============================================================================
// <Title>
// ============================================================================
```

Order sections strictly as follows, **omitting any section that would be empty**:
1. `Constants` — `const` declarations.
2. `Variables` — package-level `var` declarations (such as domain errors or context keys).
3. `Types` — structs, interfaces, type aliases, and enums.
   - *Subgroup exception*: When a category contains distinct subgroups—most notably `<module>_domain_port.go`—replace `Types` with named subgroup banners in this order: `Usecase Ports`, `PostgreSQL Ports`, and any additional port groups (`Security Ports`, `Event Ports`, `Cross-module Ports`).
4. `Constructors` — `New<Type>` functions.
5. `Methods` — functions with a receiver.
6. `Functions` — package-level functions (`Init`, `To<Module>Response`, `validate*`, mappers, seeders).

**Banner placement rules:**
- Leave one blank line between a banner and the declarations below it, and one blank line above a banner when it follows imports or another section.
- Even a single-category file includes its banner (e.g., `Init` in `<module>_module.go` sits under `Functions`; a struct-only `config_schema.go` sits under `Types`).
- On HTTP handlers, place the `Methods` banner, one blank line, and then the `// Handle ...` Swaggo comment block directly attached to `func (h *...) Handle(c fiber.Ctx) error` so `swag` parses the annotation correctly.
- Never put `===` banners inside a function body. Use concise single-line step comments (`// Adapters Out - PostgreSQL`, `// Adapters Out - Security`, `// Use Cases`, `// Adapters In - Fiber`) inside `Init`.

### 1.2 Explicit Import Aliasing & 3-Block Grouping

Every import carries an explicit alias, even when the alias matches the package name, so every identifier call site is unambiguous without checking package headers. Group imports into up to three blocks separated by a single blank line:

1. **Standard library** (lowercase alias):
   `context "context"`, `errors "errors"`, `fmt "fmt"`, `http "net/http"`, `strings "strings"`, `time "time"`, `utf8 "unicode/utf8"`
2. **Third-party packages** (lowercase or disambiguated `camelCase` alias):
   `validator "github.com/go-playground/validator/v10"`, `swaggo "github.com/gofiber/contrib/v3/swaggo"`, `fiber "github.com/gofiber/fiber/v3"`, `golangJwt "github.com/golang-jwt/jwt/v5"`, `golangBcrypt "golang.org/x/crypto/bcrypt"`, `postgresDriver "gorm.io/driver/postgres"`, `gorm "gorm.io/gorm"`
3. **Internal packages** (`<go-module>/internal/...`, `camelCase` alias prefixed with module or `shared`):
   - Module packages: `<module>`, `<module>Domain`, `<module>Usecase`, `<module>Fiber`, `<module>Dto`, `<module>Postgresql`, `<module>Mapper`, `<module>Password`, `<module>EventLog`
   - Cross-module adapter packages in `bootstrap`: `<consumer><Provider>` (e.g., `orderUser`, `orderProduct`)
   - Shared packages: `sharedDomain`, `sharedFiber`, `sharedPostgresql`, `sharedJwt`
   - Infrastructure packages: `config`, `postgresql`, `postgresqlModel`, `defaultModel`, `postgresqlSeed`

*(Only exception: blank import `_ "<go-module>/docs"` in `cmd/main.go` so Swaggo registers generated OpenAPI metadata.)*

```go
import (
	context "context"
	errors "errors"

	gorm "gorm.io/gorm"

	postgresqlModel "example.com/app/internal/infrastructure/postgresql/model"
	productMapper "example.com/app/internal/modules/product/adapter/out/postgresql/mapper"
	productDomain "example.com/app/internal/modules/product/domain"
	sharedPostgresql "example.com/app/internal/shared/adapter/out/postgresql"
)
```

### 1.3 Identifier, Variable, and Receiver Naming

- **Module Prefixing**: Prefix every exported type, constant, error, and function declared inside a module with `<Module>` (`ProductUsecaseCreate`, `ProductErrNotFound`, `ProductNameMaxLength`) and every unexported module helper with `<module>` (`validateProduct`, `productSearchScope`). This prevents name collisions across modules and makes logs, stack traces, and Swaggo schemas self-identifying.
- **Cross-Module Exception**: Name cross-module ports and their outbound adapters `<Provider>Module<Operation>` (`UserModuleGetByID`, `ProductModuleGetByID`, `NewUserModuleGetByID`) so the call site clearly states which external module capability is being invoked.
- **Injected Collaborators**:
  - In `application/` structs and constructors: `<module><Operation><Adapter>` (`productCreatePostgres`, `productUpdatePostgres`, `productGetByIDPostgres`, `orderPostgresqlTransaction`, `orderEventPublisher`, `userPasswordHasher`, `userPasswordComparer`, `userTokenService`, `userModuleGetByID`).
  - In `<module>_module.go` `Init`: `<module>Postgresql<Operation>`, `<module>Usecase<Operation>`, `<module>Fiber<Operation>`.
  - In Fiber handler structs: `usecase <module>Domain.<Module>Usecase<Operation>`.
- **Domain Values**: Name `<module>` (singular: `product`, `order`), `<module>s` (slice: `products`, `orders`), `<module>Input` (use case input struct: `productInput`, `orderInput`), or `<module><Sub>` (child entity: `orderItem`, `orderItems`).
- **Unprefixed Idioms & Primitives**: Keep Go idioms and transport/audit primitives unprefixed: `ctx`, `err`, `ok`, `i`, `id`, `email`, `password`, `createdBy`, `updatedBy`, `deletedBy`, `userID`, `page`, `pageSize`, `search`, `total`, `pagination`, `limit`, `offset`, `now`, `req`, `res`, `domainReq`, `entity`, `entities`, `result`, `token`, `claims`, `db`, `tx`.
- **Short Receivers**:
  - `uc` — application use cases (`*ProductUsecaseCreate`)
  - `h` — Fiber HTTP handlers (`*ProductFiberCreate`) and password hashers (`*UserPasswordHasher`)
  - `c` — password comparers (`*UserPasswordComparer`)
  - `request` — DTO `ToDomain` methods (`ProductCreateRequest`)
  - `e` — domain models (`*Product`), `*sharedDomain.Error`, and module PostgreSQL adapters (`*ProductPostgresqlCreate`)
  - `p` — `sharedPostgresql.Postgresql`, `sharedDomain.Pagination`, and event publishers (`*OrderEventLogPublisher`)
  - `pt` — `sharedPostgresql.PostgresqlTransaction`
  - `j` — `sharedJwt.JwtService`
  - `v` — `sharedFiber.Validator`
  - `r` — cross-module outbound adapters (`*UserModuleGetByID`)

---

## 2. Step-by-Step Workflow: Building a Module or Feature

Follow this inner-to-outer sequence when creating a new module (e.g., `invoice` or `productCategory`) or adding an operation to an existing module:

### Step 1: Error Prefix & Domain Layer (`internal/modules/<module>/domain/`)
1. **Register Error Prefix**: Add `<Module>ErrPrefixID ErrorPrefix = "<3-LETTER-CODE>"` in `internal/shared/domain/shared_domain_error.go` (e.g., `PRD`, `ORD`, `USR`, `INV`).
2. **Domain Errors (`<module>_domain_error.go`)**: Declare reusable `*sharedDomain.Error` variables via `sharedDomain.NewError` and `sharedDomain.BuildErrorID`.
3. **Domain Model (`<module>_domain_model.go`)**:
   - Define pure Go structs with **no** `json`, `query`, `uri`, `validate`, or `gorm` tags.
   - Write `New<Module>(...) (*<Module>, error)` that normalizes strings (`strings.TrimSpace`, `strings.ToLower` for emails), checks character counts via `utf8.RuneCountInString` (not `len`, which counts bytes), sets `now := time.Now().UTC()`, and populates `CreatedBy`, `UpdatedBy`, `CreatedAt`, and `UpdatedAt`.
   - Add domain mutation methods (`Update<Module>`) and ownership helpers (`IsOwnedBy(userID string) bool`).
4. **Domain Events (`<module>_domain_event.go`, optional)**: Define `<Module>Event` (`Type`, `<Entity>ID`, `OccurredAt time.Time`) and `New<Module>Event` when publishing events.
5. **Domain Ports (`<module>_domain_port.go`)**:
   - Group interfaces under `Usecase Ports`, `PostgreSQL Ports`, and any `Security Ports`, `Event Ports`, or `Cross-module Ports`.
   - Use `Execute(ctx context.Context, ...)` on use case and I/O adapter ports (`WithinTransaction` for transaction ports; pure CPU helpers like `PasswordHasher`/`PasswordComparer` omit `ctx`).
   - For cross-module reads, define lightweight consumer-owned projection structs (e.g., `OrderUser`, `OrderProductInfo`) inside the consumer's `domain` package so modules never import each other's `domain` inside their own `domain` layer.

### Step 2: Application Use Cases (`internal/modules/<module>/application/`)
1. Create one file per operation: `<module>_usecase_<operation>.go`.
2. Return the domain use case interface from `New<Module>Usecase<Operation>`.
3. Implement orchestration rules:
   - **Pagination**: Call `pagination := sharedDomain.NewPagination(page, pageSize)` and return `&sharedDomain.Page[*<module>Domain.<Module>]{Items: ..., Pagination: pagination, Total: total}`.
   - **Ownership**: On `Update` (input carries `ID` and `UpdatedBy`) or `Delete` (`id, userID`), fetch via `GetByID` first and verify `if !<module>.IsOwnedBy(...) { return ..., <module>Domain.<Module>ErrForbidden }`.
   - **Multi-table atomic writes**: Wrap persistence calls inside `uc.<module>PostgresqlTransaction.WithinTransaction(ctx, func(ctx context.Context) error { ... })`.

### Step 3: Persistence Model, Migration & Seed (`internal/infrastructure/postgresql/`)
1. **Model (`model/model_postgresql_<entity>.go`)**:
   - One file per database table.
   - Embed `defaultModel.BaseModel` and `defaultModel.DeleteModel`.
   - Implement `(Model) TableName() string` and `<Entity>Table() string` returning the singular `snake_case` table constant (`product`, `order_item`, `product_category`).
2. **Migration (`migrate.go`)**: Append `&postgresqlModel.<Entity>Model{}` to `allModels()`.
3. **Seeder (`seed/seed_postgresql_<module>.go` & `seed.go`, optional)**: Use deterministic UUIDs so `clause.OnConflict{UpdateAll: true}` remains idempotent across restarts, and register `postgresqlSeed.Seed<Module>` in `allSeeds()`.

### Step 4: Outbound Adapters (`internal/modules/<module>/adapter/out/`)
1. **Mapper (`postgresql/mapper/<module>_postgresql_mapper.go`)**: Implement `To<Module>Model`, `To<Module>Models`, `To<Module>Domain`, and `To<Module>Domains`.
2. **PostgreSQL Adapters (`postgresql/<module>_postgresql_<operation>.go`)**:
   - Embed `*sharedPostgresql.Postgresql` and always run queries through `e.GetExecutor(ctx)` so `WithinTransaction` propagates automatically.
   - Translate `errors.Is(err, gorm.ErrRecordNotFound)` into `<module>Domain.<Module>ErrNotFound`.
   - On `Update` and `Delete`, verify `result.RowsAffected > 0` (returning `<Module>ErrNotFound` when `0`).
   - On soft `Delete`, update `"deleted_by"` first, check `RowsAffected`, and then call `.Delete(&postgresqlModel.<Module>Model{})`.
   - On aggregate roots with child slices (e.g., `Order` + `Items`), copy `entity.ID`, `entity.CreatedAt`, and `entity.UpdatedAt` back onto the domain pointer instead of overwriting `*order` with a childless mapped struct, and `.Preload("Items")` on reads.
3. **Cross-Module / Security / Event Adapters**:
   - Cross-module: `adapter/out/<provider>/<consumer>_<provider>_<operation>.go` implementing `<Provider>Module<Operation>`.
   - Security: `adapter/out/password/<module>_password_{hasher,comparer}.go`.
   - Events: `adapter/out/eventLog/<module>_eventLog_publisher.go` (or message broker equivalent).

### Step 5: Inbound Fiber DTOs & Handlers (`internal/modules/<module>/adapter/in/fiber/`)
1. **DTOs (`dto/<module>_fiber_dto.go`)**:
   - Tag transport fields (`json`, `query`, `uri`) with `validate` tags (`required`, `uuid4`, `email`, `omitempty,min=1`, `omitempty,max=255`, `gte=0`, `gt=0`, `dive`).
   - Implement `(request <Module>CreateRequest) ToDomain(createdBy string)` / `(request <Module>UpdateRequest) ToDomain(updatedBy string)` and `To<Module>Response` / `To<Module>Responses`. Never expose sensitive fields like `Password` in response DTOs.
2. **Handlers (`<module>_fiber_<operation>.go`)**:
   - Bind input via `sharedFiber.Bind[URI, Query, Body](c)` passing `sharedFiber.Empty` for unused type parameters.
   - Read authenticated subject via `sharedFiber.GetAuthUserID(c)` on protected endpoints—never inspect `Authorization` headers directly in handlers.
   - On `Update`, populate `domainReq := req.Body.ToDomain(userID)` and `domainReq.ID = req.URI.ID` before calling `h.usecase.Execute(c.Context(), domainReq)`.
   - Return `sharedFiber.ResponseCreated`, `ResponseSuccess`, `ResponsePaginated`, `ResponseNoContent`, or `ResponseError`.
   - Attach complete Swaggo comments directly above `Handle`:
     - `@Tags`: Title Case with spaces (`Product`, `Product Category`), identical on every handler in the module.
     - `@Router`: Lowercase module segment with OpenAPI `{id}` braces (`/api/v1/product/{id} [get]`), **not** Fiber's `:id` syntax.
     - `@Security BearerAuth`: Include **only** on endpoints wrapped by `authMiddleware` (never add a manual `Authorization` `@Param`).

### Step 6: Wiring (`<module>_module.go`, `bootstrap/`, `config`)
1. **Module Initializer (`<module>_module.go`)**: Wire Outbound Adapters → Use Cases → Fiber Handlers → Route Group (`app.Group("/api/v1/<lowercase>")`). Register static subpaths (`/paginated`) **before** parameterized paths (`/:id`). Return any use case interface consumed by other modules.
2. **Bootstrap (`internal/bootstrap/bootstrap_module_init.go`)**: Call `<module>.Init(...)` and bridge cross-module dependencies via `New<Provider>Module<Operation>`.
3. **Configuration (`config_schema.go` & `.env.example`)**: Any field added, renamed, or removed in `internal/infrastructure/config/config_schema.go` requires a matching empty key (`NEW_VAR=`) in `.env.example` in the same change.

---

## 3. Testing Patterns (Domain, Use Cases & Fiber Handlers)

Place focused `*_test.go` files next to the package under test, following the same 6-section file banners and explicit import aliases:

- **Use Case Unit Tests (`application/<module>_usecase_<operation>_test.go`)**: Inject small fake struct implementations of domain ports instead of spinning up PostgreSQL.
- **Fiber Handler Tests (`adapter/in/fiber/<module>_fiber_<operation>_test.go`)**: Mount the handler on a test `fiber.New(fiber.Config{StructValidator: sharedFiber.NewValidator()})` instance and exercise binding, validation errors, auth locals, and JSON envelopes with `httptest.NewRequest` and `app.Test(req)`.

```go
// Fake port + use case unit test example (internal/modules/product/application/product_usecase_create_test.go)
package application_test

import (
	context "context"
	testing "testing"

	productUsecase "example.com/app/internal/modules/product/application"
	productDomain "example.com/app/internal/modules/product/domain"
)

// ============================================================================
// Types
// ============================================================================

type fakeProductPostgresqlCreate struct {
	assignedID string
	err        error
}

// ============================================================================
// Methods
// ============================================================================

func (f *fakeProductPostgresqlCreate) Execute(ctx context.Context, product *productDomain.Product) error {
	if f.err != nil {
		return f.err
	}
	product.ID = f.assignedID
	return nil
}

// ============================================================================
// Functions
// ============================================================================

func TestProductUsecaseCreate_Execute(t *testing.T) {
	repo := &fakeProductPostgresqlCreate{assignedID: "00000000-0000-4000-8000-000000000001"}
	uc := productUsecase.NewProductUsecaseCreate(repo)

	created, err := uc.Execute(context.Background(), productDomain.Product{
		Name:        "  Mechanical Keyboard  ",
		Description: "Hot-swappable 75% layout",
		Price:       12900,
		CreatedBy:   "00000000-0000-4000-8000-000000000099",
	})
	if err != nil {
		t.Fatalf("expected nil error, got %v", err)
	}
	if created.ID != repo.assignedID || created.Name != "Mechanical Keyboard" {
		t.Fatalf("unexpected created product: %+v", created)
	}
}
```
