---
name: architect-go-hexagonal
description: "Enforces Go Hexagonal Architecture (Ports and Adapters) with Fiber v3, GORM, PostgreSQL, JWT bearer auth, and Swaggo. Use whenever designing, scaffolding, implementing, testing, or refactoring Go backend services, modules, domain models, use cases, HTTP handlers, or GORM repositories—whether starting a new Go project from scratch or adding features to an existing codebase."
---

# Go Hexagonal Architecture (Ports & Adapters)

This skill defines a strict, production-ready Go Hexagonal Architecture (`Fiber v3` + `GORM` + `PostgreSQL` + `JWT` + `Swaggo`) where business rules live in framework-free `domain` and `application` layers, isolated from delivery (`adapter/in`) and infrastructure (`adapter/out`).

> **Import Path Adaptation**: Code templates use `example.com/app` as the placeholder Go module root and `user`, `product`, and `order` as domain examples. Always read the `module` directive from the target project's `go.mod` and substitute that real module path (and the project's actual domain module names) in every import and identifier.

## 1. Dependency Direction & Layer Boundaries

Dependencies point strictly **inward**—outer layers depend on inner interfaces, never the reverse:

```text
adapter/in (Fiber HTTP, DTOs) ──┐
                                ├──► application (Use Cases) ──► domain (Models, Events, Errors, Ports)
adapter/out (GORM, JWT, etc.) ──┘
```

- **`domain/`**: Pure Go business models (zero `json`/`gorm` struct tags), constructors, validation, ownership rules, domain events, `*sharedDomain.Error` definitions, and inbound/outbound port interfaces. **Never** import Fiber, GORM, PostgreSQL, `config`, `internal/infrastructure`, or another module's `domain`.
- **`application/`**: One use case per file (`<module>_usecase_<operation>.go`). Orchestrates domain constructors/methods, transactions, pagination, security ports, and cross-module ports. Depends only on its own `domain` and `sharedDomain`.
- **`adapter/in/fiber/`**: HTTP transport (`sharedFiber.Bind`, DTO `ToDomain`, use case invocation, `sharedFiber.Response*`, Swaggo annotations). Zero business validation beyond transport format tags.
- **`adapter/out/`**: Driven port implementations (`postgresql` GORM queries + `mapper/`, `password` bcrypt helpers, `eventLog` publishers, and `<provider>` cross-module adapters).
- **`<module>_module.go` & `internal/bootstrap/`**: Explicit compile-time composition root wiring outbound adapters → use cases → Fiber routes and cross-module adapters (no reflection DI containers).

## 2. Reference Module Archetypes

Pick the archetype matching the feature you are building and follow its templates in the reference guides:

| Archetype | Canonical Example | When to Use | Key Patterns |
| :--- | :--- | :--- | :--- |
| **Identity / Auth** | `user` (`USR`) | Registration, login, password hashing, JWT issuance, profile lookup | `NewUser` email normalization, `password` hasher/comparer ports, `sharedDomain.TokenService`, `GetByEmail` |
| **Single-Entity CRUD** | `product` (`PRD`) | Standard resource CRUD + paginated search + ownership + soft delete | `NewProduct`, `UpdateProduct`, `IsOwnedBy` → `ErrForbidden`, `NewPagination`, `deleted_by` + GORM soft delete |
| **Aggregate + Cross-Module + Tx + Events** | `order` (`ORD`) + `OrderItem` | Multi-table atomic writes, consuming other modules, publishing events | `WithinTransaction`, batch `CreateMultiple`, `.Preload("Items")`, `<Provider>Module<Operation>`, `eventLog` |

## 3. Directory Layout, 3-Segment Naming & Module Token Matrix

Every Go file follows `<scope>_<layer>_<name>.go` (exactly 3 underscore-separated segments; each segment uses `camelCase` when multi-word). Exceptions: `cmd/main.go`, `<module>_module.go`, and top-level infra entrypoints (`config.go`, `config_schema.go`, `db.go`, `migrate.go`, `seed.go`).

```text
.
├── cmd/main.go                                    # Swaggo API header (@securityDefinitions.apikey BearerAuth) + bootstrap calls
├── docs/                                          # Generated Swaggo artifacts
└── internal/
    ├── bootstrap/                                 # bootstrap_{config,database,app,middleware,auth}_init.go, module_init.go, server_run.go
    ├── infrastructure/
    │   ├── config/                                # config.go, config_schema.go (synced 1:1 with .env.example)
    │   └── postgresql/                            # db.go (SingularTable: true), migrate.go, seed.go, model/, seed/
    ├── modules/<module>/                          # camelCase folder (e.g. product, order, productCategory)
    │   ├── domain/                                # <module>_domain_{error,model,event,port}.go
    │   ├── application/                           # <module>_usecase_<operation>.go
    │   ├── adapter/in/fiber/                      # dto/<module>_fiber_dto.go, <module>_fiber_<operation>.go
    │   ├── adapter/out/postgresql/                # mapper/<module>_postgresql_mapper.go, <module>_postgresql_<operation>.go
    │   ├── adapter/out/<other>/                   # password/, eventLog/, or <provider>/<consumer>_<provider>_<operation>.go
    │   └── <module>_module.go                     # Module composition root: Init(...)
    └── shared/                                    # shared/domain/{error,pagination,token} & shared/adapter/{in/fiber,out/jwt,out/postgresql}
```

Adapt any single-word or multi-word domain name consistently across every artifact using this token matrix:

| Artifact | Pattern | Single-Word (`product`) | Multi-Word (`productCategory`) |
| :--- | :--- | :--- | :--- |
| Module directory & `package` | `internal/modules/<module>/` | `internal/modules/product/` (`package product`) | `internal/modules/productCategory/` (`package productCategory`) |
| Module file name | `<module>_<layer>_<name>.go` | `product_usecase_getByID.go` | `productCategory_usecase_getByID.go` |
| Exported Go identifier | `<Module><Suffix>` (`PascalCase`) | `Product`, `ProductUsecaseCreate`, `ProductErrNotFound` | `ProductCategory`, `ProductCategoryUsecaseCreate`, `ProductCategoryErrNotFound` |
| Unexported Go identifier | `<module><Suffix>` (`camelCase`) | `validateProduct`, `productSearchScope` | `validateProductCategory`, `productCategorySearchScope` |
| Internal import alias | `<module><Layer>` | `productDomain`, `productDto`, `productPostgresql` | `productCategoryDomain`, `productCategoryDto`, `productCategoryPostgresql` |
| Cross-module port / adapter | `<Provider>Module<Operation>` | `UserModuleGetByID`, `ProductModuleGetByID` | `ProductCategoryModuleGetByID` |
| Cross-module import alias | `<consumer><Provider>` | `orderUser`, `orderProduct` | `productProductCategory` |
| Error prefix (`ErrorPrefix`) | 3-letter uppercase constant | `ProductErrPrefixID = "PRD"` | `ProductCategoryErrPrefixID = "PCT"` |
| GORM model file & table | `model_postgresql_<entity>.go` / `snake_case` | `model_postgresql_product.go` → `"product"` | `model_postgresql_productCategory.go` → `"product_category"` |
| Fiber route & Swaggo `@Router` | `/api/v1/<lowercase>` (`:id` vs `{id}`) | `/api/v1/product/:id` (Fiber) / `/api/v1/product/{id}` (`@Router`) | `/api/v1/productcategory/:id` / `/api/v1/productcategory/{id}` |
| Swaggo `@Tags` | Title Case with spaces | `Product` | `Product Category` |

## 4. Reference Guides (Read On Demand)

Load only the reference files needed for your current task:

| Reference File | When to Read |
| :--- | :--- |
| **[references/conventions-and-workflow.md](references/conventions-and-workflow.md)** | **Read before creating or editing any Go file.** 6-section file banners, explicit 3-block import aliasing, identifier/variable/receiver naming, the 6-step module build sequence, and unit/HTTP testing patterns. |
| **[references/domain-and-application.md](references/domain-and-application.md)** | **Read when implementing `domain/` or `application/`.** Complete templates for domain errors, models & validation (`product`, `order` + `OrderItem`, `user`), events, port subgroups, and all use case patterns. |
| **[references/adapters-and-wiring.md](references/adapters-and-wiring.md)** | **Read when implementing `adapter/in/`, `adapter/out/`, GORM models/seeds, `<module>_module.go`, or `bootstrap_module_init.go`.** Fiber DTOs, handlers, Swaggo rules (`{id}` vs `:id`), GORM mappers/adapters, `password`, `eventLog`, cross-module adapters, and wiring. |
| **[references/foundation-and-shared.md](references/foundation-and-shared.md)** | **Read only when scaffolding a new project from scratch or modifying `cmd/main.go`, `internal/shared/`, `internal/infrastructure/`, `internal/bootstrap/`, `Makefile`, or Docker config.** Full blueprints for shared errors, pagination, generic Fiber `Bind`/responses/auth, JWT, GORM `txKey` transactions, config, migrations, seeders, and startup bootstrap. |
