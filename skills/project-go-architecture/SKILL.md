---
name: project-go-architecture
description: "Enforces Go Hexagonal Architecture (Ports and Adapters) with Fiber v3, GORM, PostgreSQL, JWT auth, and Swaggo. Use when designing, scaffolding, implementing, or refactoring Go backend modules."
---

# Project Go Hexagonal Architecture

This skill encodes the architecture, structural conventions, and implementation patterns of the Go Hexagonal Architecture template (`Fiber v3` + `GORM` + `PostgreSQL` + `JWT` + `Swaggo`).

## 0. Pre-Implementation Plan

Before writing or editing files, pick the matching reference archetype, scan existing modules, and output `### Proposed File Tree` (`[NEW]`, `[UPDATE]`, `[REUSE]`, `[DELETE]`) to confirm with the user.

## 1. Architectural Overview & Dependency Direction

Dependencies flow strictly **inward**:

```text
adapter/in (Fiber HTTP, DTOs) ──┐
                                ├──► application (Use Cases) ──► domain (Models, Errors, Ports)
adapter/out (GORM, JWT, etc.) ──┘
```

- **`domain/`**: Pure business logic (models, constructors, validation, ownership, events, errors, port interfaces). **Never** import Fiber, GORM, PostgreSQL, config, or `internal/infrastructure`.
- **`application/`**: One use case per file (`<module>_usecase_<operation>.go`). Depends only on `domain` ports and `sharedDomain`.
- **`adapter/in/fiber/`**: HTTP delivery layer (`sharedFiber.Bind`, DTO `ToDomain`, use case calls, `sharedFiber.Response*`).
- **`adapter/out/`**: Driven adapters (`postgresql`, `password`, `eventLog`, cross-module `<provider>` adapters).
- **`<module>_module.go` & `internal/bootstrap/`**: Composition root wiring adapters, use cases, Fiber routes, and cross-module dependencies.

## 2. Reference Archetypes

| Archetype | Reference Module | When to Use | Key Patterns |
| :--- | :--- | :--- | :--- |
| **Identity / Auth** | `internal/modules/exampleUser` | Registration, login, password hashing, JWT, profile lookup | `NewExampleUser`, bcrypt hasher/comparer, `sharedDomain.TokenService`, `GetByEmail` |
| **Single-Entity CRUD** | `internal/modules/exampleProduct` | Standard resource CRUD + paginated search + soft delete | `NewExampleProduct`, `IsOwnedBy` -> `ErrForbidden`, `NewPagination`, `deleted_by` |
| **Aggregate + Cross-Module + Tx + Events** | `internal/modules/exampleOrder` | Multi-table atomic writes, cross-module calls, domain events | `WithinTransaction`, `Preload`, `<Provider>Module<Operation>`, `eventLog` |

## 3. Directory Layout & 3-Segment Naming

Every Go file (except `cmd/main.go`, `<module>_module.go`, and top-level infra files `config.go`, `config_schema.go`, `db.go`, `migrate.go`, `seed.go`) follows `<scope>_<layer>_<name>.go`:

```text
internal/
├── bootstrap/                             # bootstrap_config_init.go, database, app, middleware, auth, module, server
├── infrastructure/
│   ├── config/                            # config.go, config_schema.go
│   └── postgresql/                        # db.go, migrate.go, seed.go, model/model_postgresql_<entity>.go, seed/
├── modules/<module>/                      # camelCase folder (e.g. exampleProduct)
│   ├── domain/                            # <module>_domain_{error,model,event,port}.go
│   ├── application/                       # <module>_usecase_<operation>.go
│   ├── adapter/in/fiber/                  # dto/<module>_fiber_dto.go, <module>_fiber_<operation>.go
│   ├── adapter/out/postgresql/            # mapper/<module>_postgresql_mapper.go, <module>_postgresql_<operation>.go
│   └── <module>_module.go
└── shared/                                # shared/domain/* and shared/adapter/{in,out}/*
```

## 4. Reference Guides (Read On Demand)

Load these files only when implementing or reviewing the corresponding details:

| Reference File | Contents |
| :--- | :--- |
| **[references/conventions-and-workflow.md](references/conventions-and-workflow.md)** | 6-section file banners, explicit 3-block import aliasing, identifier/receiver naming, and the 6-step module build sequence. |
| **[references/domain-and-application.md](references/domain-and-application.md)** | Copy-pasteable templates for domain errors, models, events, ports, use cases, and `shared/domain` utilities. |
| **[references/adapters-and-wiring.md](references/adapters-and-wiring.md)** | Templates for Fiber DTOs, handlers, Swagger annotations, PostgreSQL adapters/mappers, cross-module adapters, `Init`, and `bootstrap`. |

## 5. Verification Commands

Only run project commands via `Makefile` targets:
- `make fmt` — format Go code
- `make swagger` — regenerate Swagger docs after handler/DTO changes
- `make test` — run unit/handler tests
- `make build` — verify compilation
