# Project Foundation: Shared Packages, Infrastructure, Bootstrap & Tooling

Read this reference when scaffolding a new Go Hexagonal project from scratch or modifying `cmd/main.go`, `internal/shared/`, `internal/infrastructure/`, `internal/bootstrap/`, `Makefile`, or Docker configuration.

> **Import Path Adaptation**: Replace `example.com/app` with the project's actual `go.mod` module path.

## Table of Contents

1. [Shared Domain (`internal/shared/domain/`)](#1-shared-domain-internalshareddomain)
   - [`shared_domain_error.go`](#11-shared_domain_errorgo)
   - [`shared_domain_pagination.go`](#12-shared_domain_paginationgo)
   - [`shared_domain_token.go`](#13-shared_domain_tokengo)
2. [Shared Inbound Fiber Adapters (`internal/shared/adapter/in/fiber/`)](#2-shared-inbound-fiber-adapters-internalsharedadapterinfiber)
   - [`shared_fiber_request.go` (Validator & Generic `Bind`)](#21-shared_fiber_requestgo-validator--generic-bind)
   - [`shared_fiber_response.go` (Standard JSON Envelopes)](#22-shared_fiber_responsego-standard-json-envelopes)
   - [`shared_fiber_auth.go` (Bearer JWT Middleware)](#23-shared_fiber_authgo-bearer-jwt-middleware)
3. [Shared Outbound Adapters (`internal/shared/adapter/out/`)](#3-shared-outbound-adapters-internalsharedadapterout)
   - [`jwt/shared_jwt_service.go` (HS256 TokenService)](#31-jwtshared_jwt_servicego-hs256-tokenservice)
   - [`postgresql/shared_postgresql.go` & `shared_postgresql_transaction.go`](#32-postgresqlshared_postgresqlgo--shared_postgresql_transactiongo)
4. [Infrastructure (`internal/infrastructure/`)](#4-infrastructure-internalinfrastructure)
   - [`config/config_schema.go`, `config/config.go` & `.env.example`](#41-configconfig_schemago-configconfiggo--envexample)
   - [`postgresql/db.go`, `migrate.go`, `seed.go` & Default Base Models](#42-postgresqldbgo-migratego-seedgo--default-base-models)
5. [Bootstrap & Entry Point (`internal/bootstrap/` & `cmd/main.go`)](#5-bootstrap--entry-point-internalbootstrap--cmdmaingo)
6. [Project Tooling Blueprints (`Makefile`, `Dockerfile`, `docker-compose.yml`)](#6-project-tooling-blueprints-makefile-dockerfile-docker-composeyml)

---

## 1. Shared Domain (`internal/shared/domain/`)

### 1.1 `shared_domain_error.go`

```go
package sharedDomain

import (
	fmt "fmt"
	http "net/http"
)

// ============================================================================
// Constants
// ============================================================================

const (
	ErrorTypeBadRequest     ErrorType = "BAD_REQUEST"
	ErrorTypeNotFound       ErrorType = "NOT_FOUND"
	ErrorTypeInternalServer ErrorType = "INTERNAL_SERVER_ERROR"
	ErrorTypeUnauthorized   ErrorType = "UNAUTHORIZED"
	ErrorTypeForbidden      ErrorType = "FORBIDDEN"
)

const (
	SystemErrPrefixID  ErrorPrefix = "SYS"
	FiberErrPrefixID   ErrorPrefix = "FIB"
	UserErrPrefixID    ErrorPrefix = "USR"
	ProductErrPrefixID ErrorPrefix = "PRD"
	OrderErrPrefixID   ErrorPrefix = "ORD"
)

// ============================================================================
// Variables
// ============================================================================

var (
	BadRequest    = ErrorStatus{HTTPCode: http.StatusBadRequest, Type: ErrorTypeBadRequest}
	NotFound      = ErrorStatus{HTTPCode: http.StatusNotFound, Type: ErrorTypeNotFound}
	InternalError = ErrorStatus{HTTPCode: http.StatusInternalServerError, Type: ErrorTypeInternalServer}
	Unauthorized  = ErrorStatus{HTTPCode: http.StatusUnauthorized, Type: ErrorTypeUnauthorized}
	Forbidden     = ErrorStatus{HTTPCode: http.StatusForbidden, Type: ErrorTypeForbidden}
)

var (
	SystemErrInternal = NewError(InternalError, BuildErrorID(SystemErrPrefixID, "001"), "internal server error", nil)
)

var (
	FiberErrUnauthorized      = NewError(Unauthorized, BuildErrorID(FiberErrPrefixID, "001"), "unauthorized", nil)
	FiberErrInvalidURI        = NewError(BadRequest, BuildErrorID(FiberErrPrefixID, "002"), "invalid uri", nil)
	FiberErrInvalidQuery      = NewError(BadRequest, BuildErrorID(FiberErrPrefixID, "003"), "invalid query", nil)
	FiberErrInvalidBody       = NewError(BadRequest, BuildErrorID(FiberErrPrefixID, "004"), "invalid body", nil)
	FiberErrMissingAuthHeader = NewError(Unauthorized, BuildErrorID(FiberErrPrefixID, "005"), "missing authorization header", nil)
	FiberErrInvalidAuthHeader = NewError(Unauthorized, BuildErrorID(FiberErrPrefixID, "006"), "invalid authorization header", nil)
)

// ============================================================================
// Types
// ============================================================================

type ErrorType string

type ErrorPrefix string

type ErrorStatus struct {
	HTTPCode int
	Type     ErrorType
}

type Error struct {
	HTTPCode int
	Type     ErrorType
	ID       string
	Message  string
	Detail   any
}

// ============================================================================
// Methods
// ============================================================================

func (e *Error) Error() string {
	return fmt.Sprintf("%s: %s", e.ID, e.Message)
}

// ============================================================================
// Functions
// ============================================================================

func NewError(status ErrorStatus, id, message string, detail any) *Error {
	return &Error{
		HTTPCode: status.HTTPCode,
		Type:     status.Type,
		ID:       id,
		Message:  message,
		Detail:   detail,
	}
}

func BuildErrorID(prefix ErrorPrefix, id string) string {
	return string(prefix) + id
}
```

### 1.2 `shared_domain_pagination.go`

```go
package sharedDomain

// ============================================================================
// Constants
// ============================================================================

const (
	DefaultPageSize = 10
	MaxPageSize     = 100
)

// ============================================================================
// Types
// ============================================================================

type Pagination struct {
	Page     int
	PageSize int
}

type PaginationLimits struct {
	DefaultPageSize int
	MaxPageSize     int
}

type Page[T any] struct {
	Items []T
	Pagination
	Total int64
}

// ============================================================================
// Constructors
// ============================================================================

func NewPagination(page, pageSize int, limits ...PaginationLimits) Pagination {
	defaultPageSize := DefaultPageSize
	maxPageSize := MaxPageSize

	if len(limits) > 0 {
		if limits[0].DefaultPageSize > 0 {
			defaultPageSize = limits[0].DefaultPageSize
		}
		if limits[0].MaxPageSize > 0 {
			maxPageSize = limits[0].MaxPageSize
		}
	}

	if page < 1 {
		page = 1
	}
	if pageSize < 1 {
		pageSize = defaultPageSize
	}
	if pageSize > maxPageSize {
		pageSize = maxPageSize
	}

	return Pagination{Page: page, PageSize: pageSize}
}

// ============================================================================
// Methods
// ============================================================================

func (p Pagination) Limit() int {
	return p.PageSize
}

func (p Pagination) Offset() int {
	return (p.Page - 1) * p.PageSize
}
```

### 1.3 `shared_domain_token.go`

```go
package sharedDomain

import (
	context "context"
)

// ============================================================================
// Types
// ============================================================================

type TokenClaims struct {
	Subject string
}

type TokenService interface {
	Generate(ctx context.Context, subject string) (string, error)
	Parse(ctx context.Context, token string) (TokenClaims, error)
}
```

---

## 2. Shared Inbound Fiber Adapters (`internal/shared/adapter/in/fiber/`)

### 2.1 `shared_fiber_request.go` (Validator & Generic `Bind`)

```go
package fiber

import (
	errors "errors"
	reflect "reflect"
	strings "strings"

	validator "github.com/go-playground/validator/v10"
	fiber "github.com/gofiber/fiber/v3"

	sharedDomain "example.com/app/internal/shared/domain"
)

// ============================================================================
// Types
// ============================================================================

type Validator struct {
	validate *validator.Validate
}

type Request[URI any, Query any, Body any] struct {
	URI   URI
	Query Query
	Body  Body
}

type Empty struct{}

// ============================================================================
// Constructors
// ============================================================================

func NewValidator() *Validator {
	validate := validator.New()
	validate.RegisterTagNameFunc(func(field reflect.StructField) string {
		for _, tag := range []string{"json", "query", "params", "uri"} {
			name := strings.SplitN(field.Tag.Get(tag), ",", 2)[0]
			if name != "" && name != "-" {
				return name
			}
		}
		return field.Name
	})

	return &Validator{validate: validate}
}

// ============================================================================
// Methods
// ============================================================================

func (v *Validator) Validate(out any) error {
	return v.validate.Struct(out)
}

// ============================================================================
// Functions
// ============================================================================

func Bind[URI any, Query any, Body any](c fiber.Ctx) (*Request[URI, Query, Body], error) {
	var req Request[URI, Query, Body]

	if !isEmpty[URI]() {
		if err := c.Bind().URI(&req.URI); err != nil {
			return nil, invalidRequest("uri", err)
		}
	}

	if !isEmpty[Query]() {
		if err := c.Bind().Query(&req.Query); err != nil {
			return nil, invalidRequest("query", err)
		}
	}

	if !isEmpty[Body]() {
		if err := c.Bind().Body(&req.Body); err != nil {
			return nil, invalidRequest("body", err)
		}
	}

	return &req, nil
}

func isEmpty[T any]() bool {
	return reflect.TypeOf((*T)(nil)).Elem() == reflect.TypeOf(Empty{})
}

func invalidRequest(source string, err error) error {
	detail := validationErrorDetail(err)
	if len(detail) == 0 {
		detail = []string{err.Error()}
	}

	appErr := invalidRequestError(source)
	return &sharedDomain.Error{
		HTTPCode: appErr.HTTPCode,
		Type:     appErr.Type,
		ID:       appErr.ID,
		Message:  appErr.Message,
		Detail:   detail,
	}
}

func invalidRequestError(source string) *sharedDomain.Error {
	switch source {
	case "uri":
		return sharedDomain.FiberErrInvalidURI
	case "query":
		return sharedDomain.FiberErrInvalidQuery
	case "body":
		return sharedDomain.FiberErrInvalidBody
	default:
		return sharedDomain.SystemErrInternal
	}
}

func validationErrorDetail(err error) []string {
	var validationErrors validator.ValidationErrors
	if !errors.As(err, &validationErrors) {
		return nil
	}

	detail := make([]string, len(validationErrors))
	for i, fieldErr := range validationErrors {
		detail[i] = fieldErr.Error()
	}

	return detail
}
```

### 2.2 `shared_fiber_response.go` (Standard JSON Envelopes)

```go
package fiber

import (
	errors "errors"

	fiber "github.com/gofiber/fiber/v3"

	sharedDomain "example.com/app/internal/shared/domain"
)

// ============================================================================
// Types
// ============================================================================

type responseBase struct {
	Success bool                   `json:"success"`
	Data    any                    `json:"data"`
	Error   *responseBaseErrorBody `json:"error"`
}

type responseBaseErrorBody struct {
	Type    sharedDomain.ErrorType `json:"type"`
	ID      string                 `json:"id"`
	Message string                 `json:"message"`
	Detail  any                    `json:"detail,omitempty"`
}

type ResponsePaginatedData[T any] struct {
	Items    []T   `json:"items"`
	Page     int   `json:"page"`
	PageSize int   `json:"page_size"`
	Total    int64 `json:"total"`
}

// ============================================================================
// Functions
// ============================================================================

func ResponseSuccess(c fiber.Ctx, data any) error {
	return c.Status(fiber.StatusOK).JSON(responseBase{
		Success: true,
		Data:    data,
	})
}

func ResponsePaginated[T any](c fiber.Ctx, items []T, pagination sharedDomain.Pagination, total int64) error {
	return c.Status(fiber.StatusOK).JSON(responseBase{
		Success: true,
		Data: ResponsePaginatedData[T]{
			Items:    items,
			Page:     pagination.Page,
			PageSize: pagination.PageSize,
			Total:    total,
		},
	})
}

func ResponseCreated(c fiber.Ctx, data any) error {
	return c.Status(fiber.StatusCreated).JSON(responseBase{
		Success: true,
		Data:    data,
	})
}

func ResponseNoContent(c fiber.Ctx) error {
	return c.SendStatus(fiber.StatusNoContent)
}

func ResponseError(c fiber.Ctx, err error) error {
	var appErr *sharedDomain.Error
	if !errors.As(err, &appErr) {
		appErr = sharedDomain.SystemErrInternal
	}

	return c.Status(appErr.HTTPCode).JSON(responseBase{
		Success: false,
		Error: &responseBaseErrorBody{
			Type:    appErr.Type,
			ID:      appErr.ID,
			Message: appErr.Message,
			Detail:  appErr.Detail,
		},
	})
}
```

### 2.3 `shared_fiber_auth.go` (Bearer JWT Middleware)

```go
package fiber

import (
	strings "strings"

	fiber "github.com/gofiber/fiber/v3"

	sharedDomain "example.com/app/internal/shared/domain"
)

// ============================================================================
// Constants
// ============================================================================

const (
	DefaultAuthHeader     = "Authorization"
	DefaultAuthContextKey = "auth_user_id"
	DefaultAuthScheme     = "Bearer"
)

// ============================================================================
// Types
// ============================================================================

type AuthConfig struct {
	Next         func(c fiber.Ctx) bool
	TokenService sharedDomain.TokenService
	Header       string
	Scheme       string
	ContextKey   string
	ErrorHandler func(c fiber.Ctx, err error) error
}

// ============================================================================
// Constructors
// ============================================================================

func NewAuth(config AuthConfig) fiber.Handler {
	if config.Header == "" {
		config.Header = DefaultAuthHeader
	}
	if config.Scheme == "" {
		config.Scheme = DefaultAuthScheme
	}
	if config.ContextKey == "" {
		config.ContextKey = DefaultAuthContextKey
	}

	errorHandler := config.ErrorHandler
	if errorHandler == nil {
		errorHandler = func(c fiber.Ctx, err error) error {
			return ResponseError(c, err)
		}
	}

	return func(c fiber.Ctx) error {
		if config.Next != nil && config.Next(c) {
			return c.Next()
		}

		header := strings.TrimSpace(c.Get(config.Header))
		if header == "" {
			return errorHandler(c, sharedDomain.FiberErrMissingAuthHeader)
		}

		parts := strings.SplitN(header, " ", 2)
		if len(parts) != 2 || !strings.EqualFold(parts[0], config.Scheme) || strings.TrimSpace(parts[1]) == "" {
			return errorHandler(c, sharedDomain.FiberErrInvalidAuthHeader)
		}

		claims, err := config.TokenService.Parse(c.Context(), strings.TrimSpace(parts[1]))
		if err != nil {
			return errorHandler(c, sharedDomain.FiberErrUnauthorized)
		}

		c.Locals(config.ContextKey, claims.Subject)
		return c.Next()
	}
}

// ============================================================================
// Functions
// ============================================================================

func GetAuthUserID(c fiber.Ctx, contextKey ...string) string {
	key := DefaultAuthContextKey
	if len(contextKey) > 0 && contextKey[0] != "" {
		key = contextKey[0]
	}

	if subject, ok := c.Locals(key).(string); ok {
		return subject
	}

	return ""
}
```

---

## 3. Shared Outbound Adapters (`internal/shared/adapter/out/`)

### 3.1 `jwt/shared_jwt_service.go` (HS256 TokenService)

```go
package jwt

import (
	context "context"
	time "time"

	golangJwt "github.com/golang-jwt/jwt/v5"

	sharedDomain "example.com/app/internal/shared/domain"
)

// ============================================================================
// Types
// ============================================================================

type JwtService struct {
	secret []byte
	expiry time.Duration
}

// ============================================================================
// Constructors
// ============================================================================

func NewJwtService(secret string, expiryHours int) *JwtService {
	return &JwtService{
		secret: []byte(secret),
		expiry: time.Duration(expiryHours) * time.Hour,
	}
}

// ============================================================================
// Methods
// ============================================================================

func (j *JwtService) Generate(ctx context.Context, subject string) (string, error) {
	now := time.Now().UTC()

	claims := golangJwt.RegisteredClaims{
		Subject:   subject,
		IssuedAt:  golangJwt.NewNumericDate(now),
		ExpiresAt: golangJwt.NewNumericDate(now.Add(j.expiry)),
	}

	token := golangJwt.NewWithClaims(golangJwt.SigningMethodHS256, claims)
	return token.SignedString(j.secret)
}

func (j *JwtService) Parse(ctx context.Context, token string) (sharedDomain.TokenClaims, error) {
	claims := &golangJwt.RegisteredClaims{}

	parsed, err := golangJwt.ParseWithClaims(token, claims, func(t *golangJwt.Token) (any, error) {
		return j.secret, nil
	}, golangJwt.WithValidMethods([]string{golangJwt.SigningMethodHS256.Alg()}))
	if err != nil || !parsed.Valid {
		return sharedDomain.TokenClaims{}, sharedDomain.FiberErrUnauthorized
	}

	return sharedDomain.TokenClaims{Subject: claims.Subject}, nil
}
```

### 3.2 `postgresql/shared_postgresql.go` & `shared_postgresql_transaction.go`

Context-propagated transactions allow use cases to group multiple repository calls atomically without leaking `*gorm.DB` into `domain` or `application`:

```go
// internal/shared/adapter/out/postgresql/shared_postgresql.go
package postgresql

import (
	context "context"

	gorm "gorm.io/gorm"
)

// ============================================================================
// Variables
// ============================================================================

var txKey = txKeyType{}

// ============================================================================
// Types
// ============================================================================

type txKeyType struct{}

type Postgresql struct {
	DB *gorm.DB
}

// ============================================================================
// Constructors
// ============================================================================

func NewPostgresql(db *gorm.DB) *Postgresql {
	return &Postgresql{DB: db}
}

// ============================================================================
// Methods
// ============================================================================

func (p *Postgresql) GetExecutor(ctx context.Context) *gorm.DB {
	if tx, ok := ctx.Value(txKey).(*gorm.DB); ok {
		return tx.WithContext(ctx)
	}
	return p.DB.WithContext(ctx)
}
```

```go
// internal/shared/adapter/out/postgresql/shared_postgresql_transaction.go
package postgresql

import (
	context "context"
	fmt "fmt"

	gorm "gorm.io/gorm"
)

// ============================================================================
// Types
// ============================================================================

type PostgresqlTransaction struct {
	postgresql *Postgresql
}

// ============================================================================
// Constructors
// ============================================================================

func NewPostgresqlTransaction(postgresql *Postgresql) *PostgresqlTransaction {
	return &PostgresqlTransaction{postgresql: postgresql}
}

// ============================================================================
// Methods
// ============================================================================

func (pt *PostgresqlTransaction) WithinTransaction(ctx context.Context, fn func(ctx context.Context) error) error {
	if _, ok := ctx.Value(txKey).(*gorm.DB); ok {
		return fn(ctx)
	}

	err := pt.postgresql.DB.WithContext(ctx).Transaction(func(tx *gorm.DB) error {
		txCtx := context.WithValue(ctx, txKey, tx)
		return fn(txCtx)
	})
	if err != nil {
		return fmt.Errorf("transaction error: %w", err)
	}

	return nil
}
```

---

## 4. Infrastructure (`internal/infrastructure/`)

### 4.1 `config/config_schema.go`, `config/config.go` & `.env.example`

```go
// internal/infrastructure/config/config_schema.go
package config

// ============================================================================
// Types
// ============================================================================

type Config struct {
	App        App
	PostgreSQL PostgreSQL
	JWT        JWT
}

type App struct {
	Port string `envconfig:"APP_PORT" default:"8080"`
}

type JWT struct {
	Secret      string `envconfig:"JWT_SECRET" required:"true"`
	ExpiryHours int    `envconfig:"JWT_EXPIRY_HOURS" default:"24"`
}

type PostgreSQL struct {
	DBHost     string `envconfig:"POSTGRESQL_HOST" default:"localhost"`
	DBPort     string `envconfig:"POSTGRESQL_PORT" default:"5432"`
	DBUser     string `envconfig:"POSTGRESQL_USER" required:"true"`
	DBPassword string `envconfig:"POSTGRESQL_PASSWORD" required:"true"`
	DBName     string `envconfig:"POSTGRESQL_NAME" required:"true"`
	DBSSLMode  string `envconfig:"POSTGRESQL_SSLMODE" default:"disable"`
}
```

```go
// internal/infrastructure/config/config.go
package config

import (
	log "log"

	godotenv "github.com/joho/godotenv"
	envconfig "github.com/kelseyhightower/envconfig"
)

// ============================================================================
// Functions
// ============================================================================

func LoadConfig() (*Config, error) {
	if err := godotenv.Load(); err != nil {
		log.Println("No .env file found")
	}

	var cfg Config
	if err := envconfig.Process("", &cfg); err != nil {
		return nil, err
	}

	return &cfg, nil
}
```

```dotenv
# .env.example (declare keys only with empty values; never commit real secrets)
# App Configuration
APP_PORT=

# PostgreSQL Configuration
POSTGRESQL_HOST=
POSTGRESQL_PORT=
POSTGRESQL_USER=
POSTGRESQL_PASSWORD=
POSTGRESQL_NAME=
POSTGRESQL_SSLMODE=

# JWT Configuration
JWT_SECRET=
JWT_EXPIRY_HOURS=
```

### 4.2 `postgresql/db.go`, `migrate.go`, `seed.go` & Default Base Models

```go
// internal/infrastructure/postgresql/db.go
package postgresql

import (
	fmt "fmt"
	log "log"
	time "time"

	postgresDriver "gorm.io/driver/postgres"
	gorm "gorm.io/gorm"
	schema "gorm.io/gorm/schema"

	config "example.com/app/internal/infrastructure/config"
)

// ============================================================================
// Functions
// ============================================================================

func NewDBConnection(cfg *config.Config) (*gorm.DB, error) {
	dsn := fmt.Sprintf(
		"host=%s port=%s user=%s password=%s dbname=%s sslmode=%s",
		cfg.PostgreSQL.DBHost,
		cfg.PostgreSQL.DBPort,
		cfg.PostgreSQL.DBUser,
		cfg.PostgreSQL.DBPassword,
		cfg.PostgreSQL.DBName,
		cfg.PostgreSQL.DBSSLMode,
	)

	db, err := gorm.Open(postgresDriver.Open(dsn), &gorm.Config{
		NamingStrategy: schema.NamingStrategy{
			SingularTable: true,
		},
	})
	if err != nil {
		return nil, fmt.Errorf("failed to connect to database: %w", err)
	}

	sqlDB, err := db.DB()
	if err != nil {
		return nil, fmt.Errorf("failed to get database connection: %w", err)
	}

	sqlDB.SetMaxOpenConns(25)
	sqlDB.SetMaxIdleConns(25)
	sqlDB.SetConnMaxLifetime(5 * time.Minute)

	if err := sqlDB.Ping(); err != nil {
		return nil, fmt.Errorf("failed to ping database: %w", err)
	}

	log.Println("Database connection established")
	return db, nil
}
```

```go
// internal/infrastructure/postgresql/migrate.go
package postgresql

import (
	log "log"

	gorm "gorm.io/gorm"

	postgresqlModel "example.com/app/internal/infrastructure/postgresql/model"
)

// ============================================================================
// Functions
// ============================================================================

func allModels() []any {
	return []any{
		&postgresqlModel.UserModel{},
		&postgresqlModel.ProductModel{},
		&postgresqlModel.OrderModel{},
		&postgresqlModel.OrderItemModel{},
	}
}

func RunMigrations(db *gorm.DB) {
	if err := db.Exec(`CREATE EXTENSION IF NOT EXISTS "uuid-ossp"`).Error; err != nil {
		log.Fatalf("UUID extension migration failed to run: %v", err)
	}

	if err := db.AutoMigrate(allModels()...); err != nil {
		log.Fatalf("Auto migration failed to run: %v", err)
	}

	log.Println("Auto migrations executed successfully")
}
```

```go
// internal/infrastructure/postgresql/seed.go
package postgresql

import (
	log "log"

	gorm "gorm.io/gorm"
	clause "gorm.io/gorm/clause"

	postgresqlSeed "example.com/app/internal/infrastructure/postgresql/seed"
)

// ============================================================================
// Functions
// ============================================================================

func allSeeds() []func() any {
	return []func() any{
		postgresqlSeed.SeedUser,
		postgresqlSeed.SeedProduct,
		postgresqlSeed.SeedOrder,
	}
}

func RunSeeders(db *gorm.DB) {
	for _, seed := range allSeeds() {
		if err := db.Clauses(clause.OnConflict{UpdateAll: true}).Create(seed()).Error; err != nil {
			log.Fatalf("Seeders failed to run: %v", err)
		}
	}

	log.Println("Seeders executed successfully")
}
```

```go
// internal/infrastructure/postgresql/model/default/model_postgresql_base.go
package model

import (
	time "time"
)

// ============================================================================
// Types
// ============================================================================

type BaseModel struct {
	ID        string    `gorm:"column:id;type:uuid;primaryKey;default:uuid_generate_v4()"`
	CreatedBy string    `gorm:"column:created_by;type:varchar(255);not null"`
	CreatedAt time.Time `gorm:"column:created_at;not null"`
	UpdatedBy string    `gorm:"column:updated_by;type:varchar(255);not null"`
	UpdatedAt time.Time `gorm:"column:updated_at;not null"`
}
```

```go
// internal/infrastructure/postgresql/model/default/model_postgresql_delete.go
package model

import (
	gorm "gorm.io/gorm"
)

// ============================================================================
// Types
// ============================================================================

type DeleteModel struct {
	DeletedBy string         `gorm:"column:deleted_by;type:varchar(255)"`
	DeletedAt gorm.DeletedAt `gorm:"column:deleted_at;index"`
}
```

---

## 5. Bootstrap & Entry Point (`internal/bootstrap/` & `cmd/main.go`)

Keep `internal/bootstrap/` split by concern—one file per startup topic (`bootstrap_config_init.go`, `bootstrap_database_init.go`, `bootstrap_app_init.go`, `bootstrap_middleware_init.go`, `bootstrap_auth_init.go`, `bootstrap_module_init.go`, `bootstrap_server_run.go`):

- **`bootstrap_config_init.go`**: `InitConfig() *config.Config` calling `config.LoadConfig()`.
- **`bootstrap_database_init.go`**: `InitDatabase(cfg *config.Config) *gorm.DB` (connects, runs `RunMigrations`, runs `RunSeeders`) and `CloseDatabase(db *gorm.DB)`.
- **`bootstrap_app_init.go`**: `InitApp() *fiber.App` returning `fiber.New(fiber.Config{StructValidator: sharedFiber.NewValidator()})`.
- **`bootstrap_middleware_init.go`**: Registers `logger.New()`, `cors.New(...)`, and Swaggo UI at `/swagger/*` (`DocExpansion: "none"`, `PersistAuthorization: true`).
- **`bootstrap_auth_init.go`**: `InitAuth(cfg *config.Config) (sharedDomain.TokenService, fiber.Handler)` wiring `sharedJwt.NewJwtService` and `sharedFiber.NewAuth`.
- **`bootstrap_module_init.go`**: `InitModules(...)` (see [adapters-and-wiring.md §5.3](adapters-and-wiring.md#53-bootstrap-module-wiring-internalbootstrapbootstrap_module_initgo)).
- **`bootstrap_server_run.go`**: `RunServer(app *fiber.App, cfg *config.Config)` listening on `":" + cfg.App.Port` in a goroutine and shutting down cleanly on `os.Interrupt` / `syscall.SIGTERM` via `app.ShutdownWithTimeout(10 * time.Second)`.

```go
// cmd/main.go
package main

import (
	_ "example.com/app/docs"
	bootstrap "example.com/app/internal/bootstrap"
)

// ============================================================================
// Functions
// ============================================================================

// @title Application API
// @version 1.0
// @description REST API built with Go Hexagonal Architecture.
// @BasePath /

// @securityDefinitions.apikey BearerAuth
// @in header
// @name Authorization
// @description Type "Bearer" followed by a space and the JWT token.
func main() {
	cfg := bootstrap.InitConfig()

	db := bootstrap.InitDatabase(cfg)
	defer bootstrap.CloseDatabase(db)

	app := bootstrap.InitApp()
	bootstrap.InitMiddleware(app)

	tokenService, authMiddleware := bootstrap.InitAuth(cfg)
	bootstrap.InitModules(app, db, tokenService, authMiddleware)

	bootstrap.RunServer(app, cfg)
}
```

---

## 6. Project Tooling Blueprints (`Makefile`, `Dockerfile`, `docker-compose.yml`)

```makefile
# Makefile
compose-up:
	docker-compose up --build --remove-orphans

compose-down:
	docker-compose down

swagger:
	go run github.com/swaggo/swag/cmd/swag@v1.16.6 init -g cmd/main.go --parseDependency --parseInternal

db-up:
	docker-compose up -d db --remove-orphans

test:
	go test -v ./...

fmt:
	go fmt ./...

build:
	go build -o bin/app cmd/main.go

run: swagger db-up
	go run cmd/main.go
```

```yaml
# docker-compose.yml (env keys aligned with internal/infrastructure/config/config_schema.go)
services:
  app:
    build: .
    ports:
      - "8080:8080"
    environment:
      - APP_PORT=8080
      - POSTGRESQL_HOST=db
      - POSTGRESQL_PORT=5432
      - POSTGRESQL_USER=postgres
      - POSTGRESQL_PASSWORD=postgres
      - POSTGRESQL_NAME=app_db
      - POSTGRESQL_SSLMODE=disable
      - JWT_SECRET=change-me-in-production
      - JWT_EXPIRY_HOURS=24
    depends_on:
      - db
    restart: on-failure

  db:
    image: postgres:15-alpine
    environment:
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=postgres
      - POSTGRES_DB=app_db
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```
