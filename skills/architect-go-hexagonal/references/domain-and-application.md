# Domain, Shared Domain, and Application Layer Templates

> **Import Path Adaptation**: Replace `example.com/app` with the `module` path from the target project's `go.mod`, and replace `product` / `order` / `user` with your project's domain module names.

## Table of Contents

1. [Shared Domain Contracts (`internal/shared/domain/`)](#1-shared-domain-contracts-internalshareddomain)
   - [Error System & Module Prefixes (`shared_domain_error.go`)](#11-error-system--module-prefixes-shared_domain_errorgo)
   - [Pagination (`shared_domain_pagination.go`)](#12-pagination-shared_domain_paginationgo)
   - [Token Service (`shared_domain_token.go`)](#13-token-service-shared_domain_tokengo)
2. [Module Domain Layer (`internal/modules/<module>/domain/`)](#2-module-domain-layer-internalmodulesmoduledomain)
   - [Domain Errors (`<module>_domain_error.go`)](#21-domain-errors-module_domain_errorgo)
   - [Single-Entity Domain Model & Ownership (`product_domain_model.go`)](#22-single-entity-domain-model--ownership-product_domain_modelgo)
   - [Aggregate Domain Model with Child Entities (`order_domain_model.go`)](#23-aggregate-domain-model-with-child-entities-order_domain_modelgo)
   - [Identity Domain Model (`user_domain_model.go`)](#24-identity-domain-model-user_domain_modelgo)
   - [Domain Events (`order_domain_event.go`)](#25-domain-events-order_domain_eventgo)
   - [Domain Ports (`<module>_domain_port.go`)](#26-domain-ports-module_domain_portgo)
3. [Application Layer Use Cases (`internal/modules/<module>/application/`)](#3-application-layer-use-cases-internalmodulesmoduleapplication)
   - [Create Use Case (`product_usecase_create.go`)](#31-create-use-case-product_usecase_creatego)
   - [GetByID Use Case (`product_usecase_getByID.go`)](#32-getbyid-use-case-product_usecase_getbyidgo)
   - [GetPaginated Use Case (`product_usecase_getPaginated.go`)](#33-getpaginated-use-case-product_usecase_getpaginatedgo)
   - [Update Use Case with Ownership Check (`product_usecase_update.go`)](#34-update-use-case-with-ownership-check-product_usecase_updatego)
   - [Delete Use Case with Ownership Check (`product_usecase_delete.go`)](#35-delete-use-case-with-ownership-check-product_usecase_deletego)
   - [Aggregate Create Use Case: Cross-Module + Transaction + Event (`order_usecase_create.go`)](#36-aggregate-create-use-case-cross-module--transaction--event-order_usecase_creatego)
   - [Identity Register & Login Use Cases (`user_usecase_register.go` & `user_usecase_login.go`)](#37-identity-register--login-use-cases-user_usecase_registergo--user_usecase_logingo)

---

## 1. Shared Domain Contracts (`internal/shared/domain/`)

*(Full implementations of `internal/shared/` live in [foundation-and-shared.md](foundation-and-shared.md).)*

### 1.1 Error System & Module Prefixes (`shared_domain_error.go`)

Every module registers a unique 3-letter `ErrorPrefix` constant in `internal/shared/domain/shared_domain_error.go` and constructs typed domain errors via `sharedDomain.NewError` + `sharedDomain.BuildErrorID`:

```go
// In internal/shared/domain/shared_domain_error.go:
const (
	SystemErrPrefixID  ErrorPrefix = "SYS"
	FiberErrPrefixID   ErrorPrefix = "FIB"
	UserErrPrefixID    ErrorPrefix = "USR"
	ProductErrPrefixID ErrorPrefix = "PRD"
	OrderErrPrefixID   ErrorPrefix = "ORD"
)
```

Available `ErrorStatus` values in `sharedDomain`:
- `sharedDomain.BadRequest` (`400`, `BAD_REQUEST`)
- `sharedDomain.Unauthorized` (`401`, `UNAUTHORIZED`)
- `sharedDomain.Forbidden` (`403`, `FORBIDDEN`)
- `sharedDomain.NotFound` (`404`, `NOT_FOUND`)
- `sharedDomain.InternalError` (`500`, `INTERNAL_SERVER_ERROR`)

### 1.2 Pagination (`shared_domain_pagination.go`)

Use `sharedDomain.NewPagination(page, pageSize)` in every paginated use case rather than reimplementing page clamping:
- Defaults: `page < 1` → `1`, `pageSize < 1` → `DefaultPageSize` (`10`), `pageSize > MaxPageSize` → `MaxPageSize` (`100`).
- Custom per-use-case limits: `sharedDomain.NewPagination(page, pageSize, sharedDomain.PaginationLimits{DefaultPageSize: 20, MaxPageSize: 50})`.
- Query helpers: `pagination.Limit()` and `pagination.Offset()`.
- Use case return type: `*sharedDomain.Page[*<module>Domain.<Module>]`.

### 1.3 Token Service (`shared_domain_token.go`)

```go
type TokenClaims struct {
	Subject string
}

type TokenService interface {
	Generate(ctx context.Context, subject string) (string, error)
	Parse(ctx context.Context, token string) (TokenClaims, error)
}
```

---

## 2. Module Domain Layer (`internal/modules/<module>/domain/`)

### 2.1 Domain Errors (`<module>_domain_error.go`)

```go
package domain

import (
	sharedDomain "example.com/app/internal/shared/domain"
)

// ============================================================================
// Variables
// ============================================================================

var (
	ProductErrNotFound           = sharedDomain.NewError(sharedDomain.NotFound, sharedDomain.BuildErrorID(sharedDomain.ProductErrPrefixID, "001"), "product not found", nil)
	ProductErrInvalidName        = sharedDomain.NewError(sharedDomain.BadRequest, sharedDomain.BuildErrorID(sharedDomain.ProductErrPrefixID, "002"), "product name is required and must be 255 characters or fewer", nil)
	ProductErrDescriptionTooLong = sharedDomain.NewError(sharedDomain.BadRequest, sharedDomain.BuildErrorID(sharedDomain.ProductErrPrefixID, "003"), "product description must be 255 characters or fewer", nil)
	ProductErrInvalidPrice       = sharedDomain.NewError(sharedDomain.BadRequest, sharedDomain.BuildErrorID(sharedDomain.ProductErrPrefixID, "004"), "product price must be zero or greater", nil)
	ProductErrForbidden          = sharedDomain.NewError(sharedDomain.Forbidden, sharedDomain.BuildErrorID(sharedDomain.ProductErrPrefixID, "005"), "product can only be modified by its creator", nil)
)
```

### 2.2 Single-Entity Domain Model & Ownership (`product_domain_model.go`)

Domain models are pure Go structs without struct tags. Business invariants live in `New<Module>`, `Update<Module>`, `IsOwnedBy`, and unexported `validate*` functions under `Functions`:

```go
package domain

import (
	strings "strings"
	time "time"
	utf8 "unicode/utf8"
)

// ============================================================================
// Constants
// ============================================================================

const (
	ProductNameMaxLength        = 255
	ProductDescriptionMaxLength = 255
	ProductMinPrice             = 0
)

// ============================================================================
// Types
// ============================================================================

type Product struct {
	ID          string
	Name        string
	Description string
	Price       int64
	CreatedBy   string
	UpdatedBy   string
	CreatedAt   time.Time
	UpdatedAt   time.Time
}

// ============================================================================
// Constructors
// ============================================================================

func NewProduct(name, description string, price int64, createdBy string) (*Product, error) {
	name, description, price, err := validateProduct(name, description, price)
	if err != nil {
		return nil, err
	}

	now := time.Now().UTC()

	return &Product{
		Name:        name,
		Description: description,
		Price:       price,
		CreatedBy:   createdBy,
		UpdatedBy:   createdBy,
		CreatedAt:   now,
		UpdatedAt:   now,
	}, nil
}

// ============================================================================
// Methods
// ============================================================================

func (e *Product) UpdateProduct(name, description string, price int64, updatedBy string) error {
	name, description, price, err := validateProduct(name, description, price)
	if err != nil {
		return err
	}

	e.Name = name
	e.Description = description
	e.Price = price
	e.UpdatedBy = updatedBy
	e.UpdatedAt = time.Now().UTC()

	return nil
}

func (e *Product) IsOwnedBy(userID string) bool {
	return e.CreatedBy == userID
}

// ============================================================================
// Functions
// ============================================================================

func validateProduct(name, description string, price int64) (string, string, int64, error) {
	name, err := validateProductName(name)
	if err != nil {
		return "", "", 0, err
	}

	description, err = validateProductDescription(description)
	if err != nil {
		return "", "", 0, err
	}

	price, err = validateProductPrice(price)
	if err != nil {
		return "", "", 0, err
	}

	return name, description, price, nil
}

func validateProductName(name string) (string, error) {
	name = strings.TrimSpace(name)

	if name == "" || utf8.RuneCountInString(name) > ProductNameMaxLength {
		return "", ProductErrInvalidName
	}

	return name, nil
}

func validateProductDescription(description string) (string, error) {
	description = strings.TrimSpace(description)
	if utf8.RuneCountInString(description) > ProductDescriptionMaxLength {
		return "", ProductErrDescriptionTooLong
	}

	return description, nil
}

func validateProductPrice(price int64) (int64, error) {
	if price < ProductMinPrice {
		return 0, ProductErrInvalidPrice
	}

	return price, nil
}
```

### 2.3 Aggregate Domain Model with Child Entities (`order_domain_model.go`)

An aggregate root validates both its own fields and every child entity constructor (`NewOrderItem`), guaranteeing an invalid aggregate can never be constructed:

```go
package domain

import (
	strings "strings"
	time "time"
	utf8 "unicode/utf8"
)

// ============================================================================
// Constants
// ============================================================================

const (
	OrderNameMaxLength        = 255
	OrderDescriptionMaxLength = 255
	OrderItemNameMaxLength    = 255
	OrderItemQuantityMin      = 1
)

// ============================================================================
// Types
// ============================================================================

type Order struct {
	ID          string
	Name        string
	Description string
	UserID      string
	Items       []*OrderItem
	CreatedBy   string
	UpdatedBy   string
	CreatedAt   time.Time
	UpdatedAt   time.Time
}

type OrderItem struct {
	ID        string
	OrderID   string
	ProductID string
	Name      string
	Quantity  int
	CreatedBy string
	UpdatedBy string
	CreatedAt time.Time
	UpdatedAt time.Time
}

// ============================================================================
// Constructors
// ============================================================================

func NewOrder(name, description, userID string, orderItems []*OrderItem, createdBy string) (*Order, error) {
	name = strings.TrimSpace(name)
	if name == "" || utf8.RuneCountInString(name) > OrderNameMaxLength {
		return nil, OrderErrInvalidName
	}

	description = strings.TrimSpace(description)
	if utf8.RuneCountInString(description) > OrderDescriptionMaxLength {
		return nil, OrderErrDescriptionTooLong
	}

	userID = strings.TrimSpace(userID)
	if userID == "" {
		return nil, OrderErrInvalidUserID
	}

	if len(orderItems) == 0 {
		return nil, OrderErrNoItems
	}

	orderValidatedItems := make([]*OrderItem, len(orderItems))
	for i, orderItem := range orderItems {
		validated, err := NewOrderItem(orderItem.ProductID, orderItem.Name, orderItem.Quantity, createdBy)
		if err != nil {
			return nil, err
		}
		orderValidatedItems[i] = validated
	}

	now := time.Now().UTC()

	return &Order{
		Name:        name,
		Description: description,
		UserID:      userID,
		Items:       orderValidatedItems,
		CreatedBy:   createdBy,
		UpdatedBy:   createdBy,
		CreatedAt:   now,
		UpdatedAt:   now,
	}, nil
}

func NewOrderItem(productID, name string, quantity int, createdBy string) (*OrderItem, error) {
	name = strings.TrimSpace(name)
	if name == "" || utf8.RuneCountInString(name) > OrderItemNameMaxLength {
		return nil, OrderErrInvalidItemName
	}

	productID = strings.TrimSpace(productID)
	if productID == "" {
		return nil, OrderErrInvalidProductID
	}

	if quantity < OrderItemQuantityMin {
		return nil, OrderErrInvalidItemQuantity
	}

	now := time.Now().UTC()

	return &OrderItem{
		ProductID: productID,
		Name:      name,
		Quantity:  quantity,
		CreatedBy: createdBy,
		UpdatedBy: createdBy,
		CreatedAt: now,
		UpdatedAt: now,
	}, nil
}
```

### 2.4 Identity Domain Model (`user_domain_model.go`)

`NewUser` normalizes the email to lowercase trimmed form and validates raw password length before the `Register` use case hashes `user.Password`:

```go
package domain

import (
	strings "strings"
	time "time"
	utf8 "unicode/utf8"
)

// ============================================================================
// Constants
// ============================================================================

const (
	UserNameMaxLength     = 255
	UserEmailMaxLength    = 255
	UserPasswordMinLength = 8
)

// ============================================================================
// Types
// ============================================================================

type User struct {
	ID        string
	Name      string
	Email     string
	Password  string
	CreatedBy string
	UpdatedBy string
	CreatedAt time.Time
	UpdatedAt time.Time
}

// ============================================================================
// Constructors
// ============================================================================

func NewUser(name, email, password string, createdBy string) (*User, error) {
	name, email, password, err := validateUser(name, email, password)
	if err != nil {
		return nil, err
	}

	now := time.Now().UTC()

	return &User{
		Name:      name,
		Email:     email,
		Password:  password,
		CreatedBy: createdBy,
		UpdatedBy: createdBy,
		CreatedAt: now,
		UpdatedAt: now,
	}, nil
}

// ============================================================================
// Functions
// ============================================================================

func validateUser(name, email, password string) (string, string, string, error) {
	name = strings.TrimSpace(name)
	if name == "" || utf8.RuneCountInString(name) > UserNameMaxLength {
		return "", "", "", UserErrInvalidName
	}

	email = strings.ToLower(strings.TrimSpace(email))
	if email == "" || utf8.RuneCountInString(email) > UserEmailMaxLength || !strings.Contains(email, "@") {
		return "", "", "", UserErrInvalidEmail
	}

	if utf8.RuneCountInString(password) < UserPasswordMinLength {
		return "", "", "", UserErrInvalidPassword
	}

	return name, email, password, nil
}
```

### 2.5 Domain Events (`order_domain_event.go`)

```go
package domain

import (
	time "time"
)

// ============================================================================
// Constants
// ============================================================================

const EventTypeOrderCreated = "ORDER_CREATED"

// ============================================================================
// Types
// ============================================================================

type OrderEvent struct {
	Type       string
	OrderID    string
	OccurredAt time.Time
}

// ============================================================================
// Constructors
// ============================================================================

func NewOrderEvent(eventType, orderID string) OrderEvent {
	return OrderEvent{
		Type:       eventType,
		OrderID:    orderID,
		OccurredAt: time.Now().UTC(),
	}
}
```

### 2.6 Domain Ports (`<module>_domain_port.go`)

Replace `Types` with explicit port subgroup banners (`Usecase Ports`, `PostgreSQL Ports`, `Security Ports`, `Event Ports`, `Cross-module Ports`). Notice three key contracts:
- `Update` use case port takes `input <Module>` (with `input.ID` and `input.UpdatedBy` already populated by the inbound adapter).
- Cross-module ports use `<Provider>Module<Operation>` and return consumer-owned structs (`OrderUser`, `OrderProductInfo`) so the consumer's `domain` never imports the provider's `domain`.
- Security ports (`PasswordHasher`, `PasswordComparer`) are pure CPU helpers without `context.Context`.

#### CRUD Port Example (`product_domain_port.go`)
```go
package domain

import (
	context "context"

	sharedDomain "example.com/app/internal/shared/domain"
)

// ============================================================================
// Usecase Ports
// ============================================================================

type ProductUsecaseCreate interface {
	Execute(ctx context.Context, input Product) (*Product, error)
}

type ProductUsecaseGetByID interface {
	Execute(ctx context.Context, id string) (*Product, error)
}

type ProductUsecaseGetPaginated interface {
	Execute(ctx context.Context, page, pageSize int, search string) (*sharedDomain.Page[*Product], error)
}

type ProductUsecaseUpdate interface {
	Execute(ctx context.Context, input Product) (*Product, error)
}

type ProductUsecaseDelete interface {
	Execute(ctx context.Context, id string, userID string) error
}

// ============================================================================
// PostgreSQL Ports
// ============================================================================

type ProductPostgresqlCreate interface {
	Execute(ctx context.Context, product *Product) error
}

type ProductPostgresqlUpdate interface {
	Execute(ctx context.Context, product *Product) error
}

type ProductPostgresqlDelete interface {
	Execute(ctx context.Context, id string, deletedBy string) error
}

type ProductPostgresqlGetByID interface {
	Execute(ctx context.Context, id string) (*Product, error)
}

type ProductPostgresqlGetPaginated interface {
	Execute(ctx context.Context, limit, offset int, search string) ([]*Product, int64, error)
}
```

#### Aggregate + Event + Cross-Module + Security Port Subgroups (`order_domain_port.go` & `user_domain_port.go`)
```go
// ============================================================================
// PostgreSQL Ports (Transaction + Batch Child Insert in order_domain_port.go)
// ============================================================================

type OrderPostgresqlTransaction interface {
	WithinTransaction(ctx context.Context, fn func(ctx context.Context) error) error
}

type OrderPostgresqlCreate interface {
	Execute(ctx context.Context, order *Order) error
}

type OrderItemPostgresqlCreateMultiple interface {
	Execute(ctx context.Context, items []*OrderItem) error
}

// ============================================================================
// Event Ports (order_domain_port.go)
// ============================================================================

type OrderEventPublisher interface {
	Execute(ctx context.Context, orderEvent OrderEvent) error
}

// ============================================================================
// Cross-module Ports (order_domain_port.go)
// ============================================================================

type OrderUser struct {
	ID   string
	Name string
}

type OrderProductInfo struct {
	ID    string
	Name  string
	Price int64
}

type UserModuleGetByID interface {
	Execute(ctx context.Context, id string) (OrderUser, error)
}

type ProductModuleGetByID interface {
	Execute(ctx context.Context, id string) (OrderProductInfo, error)
}

// ============================================================================
// Security Ports (user_domain_port.go)
// ============================================================================

type UserPasswordHasher interface {
	Execute(password string) (string, error)
}

type UserPasswordComparer interface {
	Execute(hashedPassword, password string) bool
}
```

---

## 3. Application Layer Use Cases (`internal/modules/<module>/application/`)

### 3.1 Create Use Case (`product_usecase_create.go`)

```go
package application

import (
	context "context"

	productDomain "example.com/app/internal/modules/product/domain"
)

// ============================================================================
// Types
// ============================================================================

type ProductUsecaseCreate struct {
	productCreatePostgres productDomain.ProductPostgresqlCreate
}

// ============================================================================
// Constructors
// ============================================================================

func NewProductUsecaseCreate(productCreatePostgres productDomain.ProductPostgresqlCreate) productDomain.ProductUsecaseCreate {
	return &ProductUsecaseCreate{productCreatePostgres: productCreatePostgres}
}

// ============================================================================
// Methods
// ============================================================================

func (uc *ProductUsecaseCreate) Execute(ctx context.Context, productInput productDomain.Product) (*productDomain.Product, error) {
	product, err := productDomain.NewProduct(productInput.Name, productInput.Description, productInput.Price, productInput.CreatedBy)
	if err != nil {
		return nil, err
	}

	if err := uc.productCreatePostgres.Execute(ctx, product); err != nil {
		return nil, err
	}

	return product, nil
}
```

### 3.2 GetByID Use Case (`product_usecase_getByID.go`)

```go
package application

import (
	context "context"

	productDomain "example.com/app/internal/modules/product/domain"
)

// ============================================================================
// Types
// ============================================================================

type ProductUsecaseGetByID struct {
	productGetByIDPostgres productDomain.ProductPostgresqlGetByID
}

// ============================================================================
// Constructors
// ============================================================================

func NewProductUsecaseGetByID(productGetByIDPostgres productDomain.ProductPostgresqlGetByID) productDomain.ProductUsecaseGetByID {
	return &ProductUsecaseGetByID{productGetByIDPostgres: productGetByIDPostgres}
}

// ============================================================================
// Methods
// ============================================================================

func (uc *ProductUsecaseGetByID) Execute(ctx context.Context, id string) (*productDomain.Product, error) {
	return uc.productGetByIDPostgres.Execute(ctx, id)
}
```

### 3.3 GetPaginated Use Case (`product_usecase_getPaginated.go`)

```go
package application

import (
	context "context"

	productDomain "example.com/app/internal/modules/product/domain"
	sharedDomain "example.com/app/internal/shared/domain"
)

// ============================================================================
// Types
// ============================================================================

type ProductUsecaseGetPaginated struct {
	productGetPaginatedPostgres productDomain.ProductPostgresqlGetPaginated
}

// ============================================================================
// Constructors
// ============================================================================

func NewProductUsecaseGetPaginated(productGetPaginatedPostgres productDomain.ProductPostgresqlGetPaginated) productDomain.ProductUsecaseGetPaginated {
	return &ProductUsecaseGetPaginated{productGetPaginatedPostgres: productGetPaginatedPostgres}
}

// ============================================================================
// Methods
// ============================================================================

func (uc *ProductUsecaseGetPaginated) Execute(ctx context.Context, page, pageSize int, search string) (*sharedDomain.Page[*productDomain.Product], error) {
	pagination := sharedDomain.NewPagination(page, pageSize)

	products, total, err := uc.productGetPaginatedPostgres.Execute(ctx, pagination.Limit(), pagination.Offset(), search)
	if err != nil {
		return nil, err
	}

	return &sharedDomain.Page[*productDomain.Product]{
		Items:      products,
		Pagination: pagination,
		Total:      total,
	}, nil
}
```

### 3.4 Update Use Case with Ownership Check (`product_usecase_update.go`)

```go
package application

import (
	context "context"

	productDomain "example.com/app/internal/modules/product/domain"
)

// ============================================================================
// Types
// ============================================================================

type ProductUsecaseUpdate struct {
	productUpdatePostgres  productDomain.ProductPostgresqlUpdate
	productGetByIDPostgres productDomain.ProductPostgresqlGetByID
}

// ============================================================================
// Constructors
// ============================================================================

func NewProductUsecaseUpdate(
	productUpdatePostgres productDomain.ProductPostgresqlUpdate,
	productGetByIDPostgres productDomain.ProductPostgresqlGetByID,
) productDomain.ProductUsecaseUpdate {
	return &ProductUsecaseUpdate{
		productUpdatePostgres:  productUpdatePostgres,
		productGetByIDPostgres: productGetByIDPostgres,
	}
}

// ============================================================================
// Methods
// ============================================================================

func (uc *ProductUsecaseUpdate) Execute(ctx context.Context, productInput productDomain.Product) (*productDomain.Product, error) {
	product, err := uc.productGetByIDPostgres.Execute(ctx, productInput.ID)
	if err != nil {
		return nil, err
	}

	if !product.IsOwnedBy(productInput.UpdatedBy) {
		return nil, productDomain.ProductErrForbidden
	}

	if err := product.UpdateProduct(productInput.Name, productInput.Description, productInput.Price, productInput.UpdatedBy); err != nil {
		return nil, err
	}

	if err := uc.productUpdatePostgres.Execute(ctx, product); err != nil {
		return nil, err
	}

	return product, nil
}
```

### 3.5 Delete Use Case with Ownership Check (`product_usecase_delete.go`)

```go
package application

import (
	context "context"

	productDomain "example.com/app/internal/modules/product/domain"
)

// ============================================================================
// Types
// ============================================================================

type ProductUsecaseDelete struct {
	productDeletePostgres  productDomain.ProductPostgresqlDelete
	productGetByIDPostgres productDomain.ProductPostgresqlGetByID
}

// ============================================================================
// Constructors
// ============================================================================

func NewProductUsecaseDelete(
	productDeletePostgres productDomain.ProductPostgresqlDelete,
	productGetByIDPostgres productDomain.ProductPostgresqlGetByID,
) productDomain.ProductUsecaseDelete {
	return &ProductUsecaseDelete{
		productDeletePostgres:  productDeletePostgres,
		productGetByIDPostgres: productGetByIDPostgres,
	}
}

// ============================================================================
// Methods
// ============================================================================

func (uc *ProductUsecaseDelete) Execute(ctx context.Context, id string, userID string) error {
	product, err := uc.productGetByIDPostgres.Execute(ctx, id)
	if err != nil {
		return err
	}

	if !product.IsOwnedBy(userID) {
		return productDomain.ProductErrForbidden
	}

	return uc.productDeletePostgres.Execute(ctx, id, userID)
}
```

### 3.6 Aggregate Create Use Case: Cross-Module + Transaction + Event (`order_usecase_create.go`)

```go
package application

import (
	context "context"

	orderDomain "example.com/app/internal/modules/order/domain"
)

// ============================================================================
// Types
// ============================================================================

type OrderUsecaseCreate struct {
	userModuleGetByID          orderDomain.UserModuleGetByID
	productModuleGetByID       orderDomain.ProductModuleGetByID
	orderPostgresqlTransaction orderDomain.OrderPostgresqlTransaction
	orderCreatePostgres        orderDomain.OrderPostgresqlCreate
	orderCreateItemsPostgres   orderDomain.OrderItemPostgresqlCreateMultiple
	orderEventPublisher        orderDomain.OrderEventPublisher
}

// ============================================================================
// Constructors
// ============================================================================

func NewOrderUsecaseCreate(
	userModuleGetByID orderDomain.UserModuleGetByID,
	productModuleGetByID orderDomain.ProductModuleGetByID,
	orderPostgresqlTransaction orderDomain.OrderPostgresqlTransaction,
	orderCreatePostgres orderDomain.OrderPostgresqlCreate,
	orderCreateItemsPostgres orderDomain.OrderItemPostgresqlCreateMultiple,
	orderEventPublisher orderDomain.OrderEventPublisher,
) orderDomain.OrderUsecaseCreate {
	return &OrderUsecaseCreate{
		userModuleGetByID:          userModuleGetByID,
		productModuleGetByID:       productModuleGetByID,
		orderPostgresqlTransaction: orderPostgresqlTransaction,
		orderCreatePostgres:        orderCreatePostgres,
		orderCreateItemsPostgres:   orderCreateItemsPostgres,
		orderEventPublisher:        orderEventPublisher,
	}
}

// ============================================================================
// Methods
// ============================================================================

func (uc *OrderUsecaseCreate) Execute(ctx context.Context, orderInput orderDomain.Order) (*orderDomain.Order, error) {
	if _, err := uc.userModuleGetByID.Execute(ctx, orderInput.UserID); err != nil {
		return nil, err
	}

	for _, orderItem := range orderInput.Items {
		orderProductInfo, err := uc.productModuleGetByID.Execute(ctx, orderItem.ProductID)
		if err != nil {
			return nil, err
		}
		orderItem.Name = orderProductInfo.Name
	}

	order, err := orderDomain.NewOrder(orderInput.Name, orderInput.Description, orderInput.UserID, orderInput.Items, orderInput.CreatedBy)
	if err != nil {
		return nil, err
	}

	err = uc.orderPostgresqlTransaction.WithinTransaction(ctx, func(ctx context.Context) error {
		if err := uc.orderCreatePostgres.Execute(ctx, order); err != nil {
			return err
		}

		for _, orderItem := range order.Items {
			orderItem.OrderID = order.ID
		}

		return uc.orderCreateItemsPostgres.Execute(ctx, order.Items)
	})
	if err != nil {
		return nil, err
	}

	orderEvent := orderDomain.NewOrderEvent(orderDomain.EventTypeOrderCreated, order.ID)
	if err := uc.orderEventPublisher.Execute(ctx, orderEvent); err != nil {
		return nil, err
	}

	return order, nil
}
```

### 3.7 Identity Register & Login Use Cases (`user_usecase_register.go` & `user_usecase_login.go`)

```go
// internal/modules/user/application/user_usecase_register.go
package application

import (
	context "context"

	userDomain "example.com/app/internal/modules/user/domain"
)

// ============================================================================
// Types
// ============================================================================

type UserUsecaseRegister struct {
	userPasswordHasher userDomain.UserPasswordHasher
	userCreatePostgres userDomain.UserPostgresqlCreate
}

// ============================================================================
// Constructors
// ============================================================================

func NewUserUsecaseRegister(
	userPasswordHasher userDomain.UserPasswordHasher,
	userCreatePostgres userDomain.UserPostgresqlCreate,
) userDomain.UserUsecaseRegister {
	return &UserUsecaseRegister{
		userPasswordHasher: userPasswordHasher,
		userCreatePostgres: userCreatePostgres,
	}
}

// ============================================================================
// Methods
// ============================================================================

func (uc *UserUsecaseRegister) Execute(ctx context.Context, userInput userDomain.User) (*userDomain.User, error) {
	user, err := userDomain.NewUser(userInput.Name, userInput.Email, userInput.Password, userInput.CreatedBy)
	if err != nil {
		return nil, err
	}

	hashedPassword, err := uc.userPasswordHasher.Execute(user.Password)
	if err != nil {
		return nil, err
	}
	user.Password = hashedPassword

	if err := uc.userCreatePostgres.Execute(ctx, user); err != nil {
		return nil, err
	}

	return user, nil
}
```

```go
// internal/modules/user/application/user_usecase_login.go
package application

import (
	context "context"
	strings "strings"

	userDomain "example.com/app/internal/modules/user/domain"
	sharedDomain "example.com/app/internal/shared/domain"
)

// ============================================================================
// Types
// ============================================================================

type UserUsecaseLogin struct {
	userPasswordComparer   userDomain.UserPasswordComparer
	userGetByEmailPostgres userDomain.UserPostgresqlGetByEmail
	userTokenService       sharedDomain.TokenService
}

// ============================================================================
// Constructors
// ============================================================================

func NewUserUsecaseLogin(
	userPasswordComparer userDomain.UserPasswordComparer,
	userGetByEmailPostgres userDomain.UserPostgresqlGetByEmail,
	userTokenService sharedDomain.TokenService,
) userDomain.UserUsecaseLogin {
	return &UserUsecaseLogin{
		userPasswordComparer:   userPasswordComparer,
		userGetByEmailPostgres: userGetByEmailPostgres,
		userTokenService:       userTokenService,
	}
}

// ============================================================================
// Methods
// ============================================================================

func (uc *UserUsecaseLogin) Execute(ctx context.Context, email, password string) (string, error) {
	user, err := uc.userGetByEmailPostgres.Execute(ctx, strings.ToLower(strings.TrimSpace(email)))
	if err != nil {
		return "", userDomain.UserErrInvalidCredentials
	}

	if !uc.userPasswordComparer.Execute(user.Password, password) {
		return "", userDomain.UserErrInvalidCredentials
	}

	token, err := uc.userTokenService.Generate(ctx, user.ID)
	if err != nil {
		return "", err
	}

	return token, nil
}
```
