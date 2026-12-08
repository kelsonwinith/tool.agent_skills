# Adapters, Persistence Models, and Module Wiring Templates

> **Import Path Adaptation**: Replace `example.com/app` with the `module` path from the target project's `go.mod`, and replace `product` / `order` / `user` with your project's domain module names.

## Table of Contents

1. [Inbound Fiber Adapters (`internal/modules/<module>/adapter/in/fiber/`)](#1-inbound-fiber-adapters-internalmodulesmoduleadapterinfiber)
   - [DTOs & Domain Mapping (`dto/<module>_fiber_dto.go`)](#11-dtos--domain-mapping-dtomodule_fiber_dtogo)
   - [Fiber Handlers & Swaggo Annotations (`<module>_fiber_<operation>.go`)](#12-fiber-handlers--swaggo-annotations-module_fiber_operationgo)
2. [Outbound PostgreSQL Adapters (`internal/modules/<module>/adapter/out/postgresql/`)](#2-outbound-postgresql-adapters-internalmodulesmoduleadapteroutpostgresql)
   - [Domain <-> GORM Model Mapper (`mapper/<module>_postgresql_mapper.go`)](#21-domain---gorm-model-mapper-mappermodule_postgresql_mappergo)
   - [Create & Batch CreateMultiple Adapters](#22-create--batch-createmultiple-adapters)
   - [GetByID Adapter (`<module>_postgresql_getByID.go`)](#23-getbyid-adapter-module_postgresql_getbyidgo)
   - [GetPaginated Adapter (`<module>_postgresql_getPaginated.go`)](#24-getpaginated-adapter-module_postgresql_getpaginatedgo)
   - [Update Adapter (`<module>_postgresql_update.go`)](#25-update-adapter-module_postgresql_updatego)
   - [Soft Delete Adapter (`<module>_postgresql_delete.go`)](#26-soft-delete-adapter-module_postgresql_deletego)
3. [Cross-Module, Security & Event Outbound Adapters](#3-cross-module-security--event-outbound-adapters)
   - [Cross-Module Adapter (`adapter/out/<provider>/<consumer>_<provider>_<operation>.go`)](#31-cross-module-adapter-adapteroutproviderconsumer_provider_operationgo)
   - [Security Password Adapters (`adapter/out/password/<module>_password_{hasher,comparer}.go`)](#32-security-password-adapters-adapteroutpasswordmodule_password_hashercomparergo)
   - [Event Publisher Adapter (`adapter/out/eventLog/<module>_eventLog_publisher.go`)](#33-event-publisher-adapter-adapterouteventlogmodule_eventlog_publishergo)
4. [Persistence Models, Migrations, Seeders & Config](#4-persistence-models-migrations-seeders--config)
   - [GORM Persistence Models (`model/model_postgresql_<entity>.go`)](#41-gorm-persistence-models-modelmodel_postgresql_entitygo)
   - [Migrations & Deterministic Seeders (`migrate.go`, `seed.go`, `seed_postgresql_<module>.go`)](#42-migrations--deterministic-seeders-migratego-seedgo-seed_postgresql_modulego)
   - [Config Schema Sync (`config_schema.go` & `.env.example`)](#43-config-schema-sync-config_schemago--envexample)
5. [Module Initializer & Bootstrap Wiring](#5-module-initializer--bootstrap-wiring)
   - [Baseline CRUD Module `Init` (`product_module.go`)](#51-baseline-crud-module-init-product_modulego)
   - [Aggregate + Transaction + Cross-Module `Init` (`order_module.go`)](#52-aggregate--transaction--cross-module-init-order_modulego)
   - [Bootstrap Module Wiring (`internal/bootstrap/bootstrap_module_init.go`)](#53-bootstrap-module-wiring-internalbootstrapbootstrap_module_initgo)

---

## 1. Inbound Fiber Adapters (`internal/modules/<module>/adapter/in/fiber/`)

### 1.1 DTOs & Domain Mapping (`dto/<module>_fiber_dto.go`)

- Always name the receiver on request DTO `ToDomain` methods `request`.
- Place `To<Module>Response` and `To<Module>Responses` under the `Functions` banner.
- `sharedFiber.NewValidator()` inspects `json`, `query`, `params`, and `uri` tags automatically for `validate:"..."` errors.
- Never include sensitive fields (such as `Password`) on response DTOs.

#### Single-Entity CRUD DTOs (`product_fiber_dto.go`)
```go
package dto

import (
	time "time"

	productDomain "example.com/app/internal/modules/product/domain"
)

// ============================================================================
// Types
// ============================================================================

type ProductResponse struct {
	ID          string    `json:"id"`
	Name        string    `json:"name"`
	Description string    `json:"description"`
	Price       int64     `json:"price"`
	CreatedBy   string    `json:"created_by"`
	UpdatedBy   string    `json:"updated_by"`
	CreatedAt   time.Time `json:"created_at"`
	UpdatedAt   time.Time `json:"updated_at"`
}

type ProductRequestParams struct {
	ID string `uri:"id" validate:"required,uuid4"`
}

type ProductGetPaginatedQuery struct {
	Page     int    `query:"page" validate:"omitempty,min=1"`
	PageSize int    `query:"page_size" validate:"omitempty,min=1"`
	Search   string `query:"search" validate:"omitempty,max=255"`
}

type ProductCreateRequest struct {
	Name        string `json:"name" validate:"required"`
	Description string `json:"description" validate:"omitempty,max=255"`
	Price       int64  `json:"price" validate:"gte=0"`
}

type ProductUpdateRequest struct {
	Name        string `json:"name" validate:"required"`
	Description string `json:"description" validate:"omitempty,max=255"`
	Price       int64  `json:"price" validate:"gte=0"`
}

// ============================================================================
// Methods
// ============================================================================

func (request ProductCreateRequest) ToDomain(createdBy string) productDomain.Product {
	return productDomain.Product{
		Name:        request.Name,
		Description: request.Description,
		Price:       request.Price,
		CreatedBy:   createdBy,
		UpdatedBy:   createdBy,
	}
}

func (request ProductUpdateRequest) ToDomain(updatedBy string) productDomain.Product {
	return productDomain.Product{
		Name:        request.Name,
		Description: request.Description,
		Price:       request.Price,
		UpdatedBy:   updatedBy,
	}
}

// ============================================================================
// Functions
// ============================================================================

func ToProductResponse(product *productDomain.Product) ProductResponse {
	return ProductResponse{
		ID:          product.ID,
		Name:        product.Name,
		Description: product.Description,
		Price:       product.Price,
		CreatedBy:   product.CreatedBy,
		UpdatedBy:   product.UpdatedBy,
		CreatedAt:   product.CreatedAt,
		UpdatedAt:   product.UpdatedAt,
	}
}

func ToProductResponses(products []*productDomain.Product) []ProductResponse {
	res := make([]ProductResponse, len(products))
	for i, product := range products {
		res[i] = ToProductResponse(product)
	}
	return res
}
```

#### Nested Aggregate Request DTO (`order_fiber_dto.go` excerpt)
Use `validate:"required,min=1,dive"` on child slices so `validator` descends into each element:
```go
type OrderCreateRequest struct {
	Name        string                   `json:"name" validate:"required,max=255"`
	Description string                   `json:"description" validate:"omitempty,max=255"`
	UserID      string                   `json:"user_id" validate:"required,uuid4"`
	Items       []OrderItemCreateRequest `json:"items" validate:"required,min=1,dive"`
}

type OrderItemCreateRequest struct {
	ProductID string `json:"product_id" validate:"required,uuid4"`
	Quantity  int    `json:"quantity" validate:"required,gt=0"`
}
```

### 1.2 Fiber Handlers & Swaggo Annotations (`<module>_fiber_<operation>.go`)

**Handler & Swaggo rules:**
- Bind inputs via `sharedFiber.Bind[URI, Query, Body](c)` and pass `sharedFiber.Empty` for unused generic slots.
- Read authenticated subject via `sharedFiber.GetAuthUserID(c)` on routes guarded by `authMiddleware` (for public registration where no user is authenticated yet, pass `""` to `req.Body.ToDomain("")`).
- Return responses strictly through `sharedFiber.ResponseCreated` (`201`), `ResponseSuccess` (`200`), `ResponsePaginated` (`200`), `ResponseNoContent` (`204`), or `ResponseError`.
- **Path parameter syntax distinction**: Fiber route registration in `<module>_module.go` uses `:id` (`/:id`), whereas Swaggo `@Router` comments **must** use OpenAPI braces `{id}` (`/api/v1/product/{id} [get]`).
- **`@Tags`**: Title Case with spaces (`Product`, `Order`, `Product Category`), identical across all handlers in the module. Swag splits tags on commas, not spaces.
- **`@Router`**: Lowercase module path (`/api/v1/product`, `/api/v1/productcategory/{id}`).
- **`@Security BearerAuth`**: Add **only** on endpoints guarded by `authMiddleware`. Never add a per-route `Authorization` header `@Param`, and never set global `@security` in `cmd/main.go` (which would falsely mark public endpoints as secured).

#### Create Handler (`POST /api/v1/product`)
```go
package fiber

import (
	fiber "github.com/gofiber/fiber/v3"

	productDto "example.com/app/internal/modules/product/adapter/in/fiber/dto"
	productDomain "example.com/app/internal/modules/product/domain"
	sharedFiber "example.com/app/internal/shared/adapter/in/fiber"
)

// ============================================================================
// Types
// ============================================================================

type ProductFiberCreate struct {
	usecase productDomain.ProductUsecaseCreate
}

// ============================================================================
// Constructors
// ============================================================================

func NewProductFiberCreate(usecase productDomain.ProductUsecaseCreate) *ProductFiberCreate {
	return &ProductFiberCreate{usecase: usecase}
}

// ============================================================================
// Methods
// ============================================================================

// Handle CreateProduct
// @Summary Create a new product
// @Description Create a new product with the input payload
// @Tags Product
// @Accept json
// @Produce json
// @Security BearerAuth
// @Param product body productDto.ProductCreateRequest true "Create Product"
// @Success 201 {object} productDto.ProductResponse
// @Failure 400 {object} map[string]string
// @Failure 401 {object} map[string]string
// @Failure 500 {object} map[string]string
// @Router /api/v1/product [post]
func (h *ProductFiberCreate) Handle(c fiber.Ctx) error {
	req, err := sharedFiber.Bind[sharedFiber.Empty, sharedFiber.Empty, productDto.ProductCreateRequest](c)
	if err != nil {
		return sharedFiber.ResponseError(c, err)
	}

	userID := sharedFiber.GetAuthUserID(c)
	res, err := h.usecase.Execute(c.Context(), req.Body.ToDomain(userID))
	if err != nil {
		return sharedFiber.ResponseError(c, err)
	}

	return sharedFiber.ResponseCreated(c, productDto.ToProductResponse(res))
}
```

#### GetByID Handler (`GET /api/v1/product/{id}`)
```go
// ============================================================================
// Methods
// ============================================================================

// Handle GetProductByID
// @Summary Get a product by ID
// @Description Get a product by ID
// @Tags Product
// @Produce json
// @Param id path string true "Product ID"
// @Success 200 {object} productDto.ProductResponse
// @Failure 404 {object} map[string]string
// @Failure 500 {object} map[string]string
// @Router /api/v1/product/{id} [get]
func (h *ProductFiberGetByID) Handle(c fiber.Ctx) error {
	req, err := sharedFiber.Bind[productDto.ProductRequestParams, sharedFiber.Empty, sharedFiber.Empty](c)
	if err != nil {
		return sharedFiber.ResponseError(c, err)
	}

	res, err := h.usecase.Execute(c.Context(), req.URI.ID)
	if err != nil {
		return sharedFiber.ResponseError(c, err)
	}

	return sharedFiber.ResponseSuccess(c, productDto.ToProductResponse(res))
}
```

#### Paginated Handler (`GET /api/v1/product/paginated`)
```go
// ============================================================================
// Methods
// ============================================================================

// Handle GetPaginatedProducts
// @Summary Get products with pagination
// @Description Get a page of products ordered by creation date
// @Tags Product
// @Produce json
// @Param page query int false "Page number (default 1)"
// @Param page_size query int false "Items per page (default 10, max 100)"
// @Param search query string false "Search by name or description"
// @Success 200 {object} sharedFiber.ResponsePaginatedData[productDto.ProductResponse]
// @Failure 400 {object} map[string]string
// @Failure 500 {object} map[string]string
// @Router /api/v1/product/paginated [get]
func (h *ProductFiberGetPaginated) Handle(c fiber.Ctx) error {
	req, err := sharedFiber.Bind[sharedFiber.Empty, productDto.ProductGetPaginatedQuery, sharedFiber.Empty](c)
	if err != nil {
		return sharedFiber.ResponseError(c, err)
	}

	res, err := h.usecase.Execute(c.Context(), req.Query.Page, req.Query.PageSize, req.Query.Search)
	if err != nil {
		return sharedFiber.ResponseError(c, err)
	}

	return sharedFiber.ResponsePaginated(c, productDto.ToProductResponses(res.Items), res.Pagination, res.Total)
}
```

#### Update Handler (`PUT /api/v1/product/{id}`)
Attach `req.URI.ID` onto `domainReq` before calling `h.usecase.Execute`:
```go
// ============================================================================
// Methods
// ============================================================================

// Handle UpdateProduct
// @Summary Update a product
// @Description Update a product by ID
// @Tags Product
// @Accept json
// @Produce json
// @Security BearerAuth
// @Param id path string true "Product ID"
// @Param product body productDto.ProductUpdateRequest true "Update Product"
// @Success 200 {object} productDto.ProductResponse
// @Failure 400 {object} map[string]string
// @Failure 401 {object} map[string]string
// @Failure 403 {object} map[string]string
// @Failure 404 {object} map[string]string
// @Failure 500 {object} map[string]string
// @Router /api/v1/product/{id} [put]
func (h *ProductFiberUpdate) Handle(c fiber.Ctx) error {
	req, err := sharedFiber.Bind[productDto.ProductRequestParams, sharedFiber.Empty, productDto.ProductUpdateRequest](c)
	if err != nil {
		return sharedFiber.ResponseError(c, err)
	}

	userID := sharedFiber.GetAuthUserID(c)
	domainReq := req.Body.ToDomain(userID)
	domainReq.ID = req.URI.ID

	res, err := h.usecase.Execute(c.Context(), domainReq)
	if err != nil {
		return sharedFiber.ResponseError(c, err)
	}

	return sharedFiber.ResponseSuccess(c, productDto.ToProductResponse(res))
}
```

#### Delete Handler (`DELETE /api/v1/product/{id}`)
```go
// ============================================================================
// Methods
// ============================================================================

// Handle DeleteProduct
// @Summary Delete a product
// @Description Delete a product by ID
// @Tags Product
// @Produce json
// @Security BearerAuth
// @Param id path string true "Product ID"
// @Success 204
// @Failure 401 {object} map[string]string
// @Failure 403 {object} map[string]string
// @Failure 404 {object} map[string]string
// @Failure 500 {object} map[string]string
// @Router /api/v1/product/{id} [delete]
func (h *ProductFiberDelete) Handle(c fiber.Ctx) error {
	req, err := sharedFiber.Bind[productDto.ProductRequestParams, sharedFiber.Empty, sharedFiber.Empty](c)
	if err != nil {
		return sharedFiber.ResponseError(c, err)
	}

	userID := sharedFiber.GetAuthUserID(c)
	if err := h.usecase.Execute(c.Context(), req.URI.ID, userID); err != nil {
		return sharedFiber.ResponseError(c, err)
	}

	return sharedFiber.ResponseNoContent(c)
}
```

---

## 2. Outbound PostgreSQL Adapters (`internal/modules/<module>/adapter/out/postgresql/`)

### 2.1 Domain <-> GORM Model Mapper (`mapper/<module>_postgresql_mapper.go`)

For aggregate roots (like `Order` with `entity.Items`), check `if entity.Items != nil` inside `ToOrderDomain` and map each preloaded child via `ToOrderItemDomain`.

```go
package mapper

import (
	postgresqlModel "example.com/app/internal/infrastructure/postgresql/model"
	defaultModel "example.com/app/internal/infrastructure/postgresql/model/default"
	productDomain "example.com/app/internal/modules/product/domain"
)

// ============================================================================
// Functions
// ============================================================================

func ToProductModel(product *productDomain.Product) *postgresqlModel.ProductModel {
	return &postgresqlModel.ProductModel{
		BaseModel: defaultModel.BaseModel{
			ID:        product.ID,
			CreatedAt: product.CreatedAt,
			UpdatedAt: product.UpdatedAt,
			CreatedBy: product.CreatedBy,
			UpdatedBy: product.UpdatedBy,
		},
		Name:        product.Name,
		Description: product.Description,
		Price:       product.Price,
	}
}

func ToProductModels(products []*productDomain.Product) []*postgresqlModel.ProductModel {
	entities := make([]*postgresqlModel.ProductModel, len(products))
	for i, product := range products {
		entities[i] = ToProductModel(product)
	}
	return entities
}

func ToProductDomain(entity *postgresqlModel.ProductModel) *productDomain.Product {
	return &productDomain.Product{
		ID:          entity.ID,
		Name:        entity.Name,
		Description: entity.Description,
		Price:       entity.Price,
		CreatedBy:   entity.CreatedBy,
		UpdatedBy:   entity.UpdatedBy,
		CreatedAt:   entity.CreatedAt,
		UpdatedAt:   entity.UpdatedAt,
	}
}

func ToProductDomains(entities []*postgresqlModel.ProductModel) []*productDomain.Product {
	products := make([]*productDomain.Product, len(entities))
	for i, entity := range entities {
		products[i] = ToProductDomain(entity)
	}
	return products
}
```

### 2.2 Create & Batch CreateMultiple Adapters

Always run queries on `e.GetExecutor(ctx)` so `WithinTransaction` works automatically.

#### Single-Entity Create (`product_postgresql_create.go`)
```go
package postgresql

import (
	context "context"

	productMapper "example.com/app/internal/modules/product/adapter/out/postgresql/mapper"
	productDomain "example.com/app/internal/modules/product/domain"
	sharedPostgresql "example.com/app/internal/shared/adapter/out/postgresql"
)

// ============================================================================
// Types
// ============================================================================

type ProductPostgresqlCreate struct {
	*sharedPostgresql.Postgresql
}

// ============================================================================
// Constructors
// ============================================================================

func NewProductPostgresqlCreate(p *sharedPostgresql.Postgresql) *ProductPostgresqlCreate {
	return &ProductPostgresqlCreate{Postgresql: p}
}

// ============================================================================
// Methods
// ============================================================================

func (e *ProductPostgresqlCreate) Execute(ctx context.Context, product *productDomain.Product) error {
	entity := productMapper.ToProductModel(product)
	if err := e.GetExecutor(ctx).Create(entity).Error; err != nil {
		return err
	}

	*product = *productMapper.ToProductDomain(entity)
	return nil
}
```

#### Aggregate Root Create & Batch Child CreateMultiple (`order_postgresql_create.go` & `order_postgresql_itemCreateMultiple.go`)
When inserting an aggregate root whose in-memory child slice (`order.Items`) will be persisted in the next step of the transaction, copy `ID`, `CreatedAt`, and `UpdatedAt` back directly instead of overwriting `*order` (which would wipe `order.Items` to `nil`):

```go
// In order_postgresql_create.go:
func (e *OrderPostgresqlCreate) Execute(ctx context.Context, order *orderDomain.Order) error {
	entity := orderMapper.ToOrderModel(order)
	if err := e.GetExecutor(ctx).Create(entity).Error; err != nil {
		return err
	}

	order.ID = entity.ID
	order.CreatedAt = entity.CreatedAt
	order.UpdatedAt = entity.UpdatedAt
	return nil
}

// In order_postgresql_itemCreateMultiple.go:
func (e *OrderItemPostgresqlCreateMultiple) Execute(ctx context.Context, orderItems []*orderDomain.OrderItem) error {
	entities := orderMapper.ToOrderItemModels(orderItems)
	if err := e.GetExecutor(ctx).Create(entities).Error; err != nil {
		return err
	}

	for i := range entities {
		orderItems[i].ID = entities[i].ID
		orderItems[i].CreatedAt = entities[i].CreatedAt
		orderItems[i].UpdatedAt = entities[i].UpdatedAt
	}
	return nil
}
```

### 2.3 GetByID Adapter (`<module>_postgresql_getByID.go`)

Map `errors.Is(err, gorm.ErrRecordNotFound)` to `<module>Domain.<Module>ErrNotFound`. For aggregate roots (e.g., `Order`), chain `.Preload("Items")` before `.Where("id = ?", id)`:

```go
package postgresql

import (
	context "context"
	errors "errors"

	gorm "gorm.io/gorm"

	postgresqlModel "example.com/app/internal/infrastructure/postgresql/model"
	productMapper "example.com/app/internal/modules/product/adapter/out/postgresql/mapper"
	productDomain "example.com/app/internal/modules/product/domain"
	sharedPostgresql "example.com/app/internal/shared/adapter/out/postgresql"
)

// ============================================================================
// Types
// ============================================================================

type ProductPostgresqlGetByID struct {
	*sharedPostgresql.Postgresql
}

// ============================================================================
// Constructors
// ============================================================================

func NewProductPostgresqlGetByID(p *sharedPostgresql.Postgresql) *ProductPostgresqlGetByID {
	return &ProductPostgresqlGetByID{Postgresql: p}
}

// ============================================================================
// Methods
// ============================================================================

func (e *ProductPostgresqlGetByID) Execute(ctx context.Context, id string) (*productDomain.Product, error) {
	var entity postgresqlModel.ProductModel

	err := e.GetExecutor(ctx).Where("id = ?", id).First(&entity).Error
	if err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, productDomain.ProductErrNotFound
		}
		return nil, err
	}

	return productMapper.ToProductDomain(&entity), nil
}
```

### 2.4 GetPaginated Adapter (`<module>_postgresql_getPaginated.go`)

Chain `.Preload("Items")` on the `Find` query when paginating aggregate roots:

```go
// ============================================================================
// Methods
// ============================================================================

func (e *ProductPostgresqlGetPaginated) Execute(ctx context.Context, limit, offset int, search string) ([]*productDomain.Product, int64, error) {
	var total int64
	if err := productSearchScope(e.GetExecutor(ctx).Model(&postgresqlModel.ProductModel{}), search).Count(&total).Error; err != nil {
		return nil, 0, err
	}

	var entities []*postgresqlModel.ProductModel
	if err := productSearchScope(e.GetExecutor(ctx), search).
		Order("created_at DESC").
		Limit(limit).
		Offset(offset).
		Find(&entities).Error; err != nil {
		return nil, 0, err
	}

	return productMapper.ToProductDomains(entities), total, nil
}

// ============================================================================
// Functions
// ============================================================================

func productSearchScope(db *gorm.DB, search string) *gorm.DB {
	if search == "" {
		return db
	}

	pattern := "%" + search + "%"
	return db.Where("name ILIKE ? OR description ILIKE ?", pattern, pattern)
}
```

### 2.5 Update Adapter (`<module>_postgresql_update.go`)

Use a map in `Updates(...)` so zero-value updates (such as setting `Price` to `0` or clearing `Description` to `""`) are persisted rather than skipped by GORM's struct zero-value behavior:

```go
func (e *ProductPostgresqlUpdate) Execute(ctx context.Context, product *productDomain.Product) error {
	result := e.GetExecutor(ctx).
		Model(&postgresqlModel.ProductModel{}).
		Where("id = ?", product.ID).
		Updates(map[string]any{
			"name":        product.Name,
			"description": product.Description,
			"price":       product.Price,
			"updated_by":  product.UpdatedBy,
			"updated_at":  product.UpdatedAt,
		})
	if result.Error != nil {
		return result.Error
	}

	if result.RowsAffected == 0 {
		return productDomain.ProductErrNotFound
	}

	return nil
}
```

### 2.6 Soft Delete Adapter (`<module>_postgresql_delete.go`)

Stamp `deleted_by` first, confirm the active row existed (`RowsAffected > 0`), and then trigger GORM's soft delete (`deleted_at`):

```go
func (e *ProductPostgresqlDelete) Execute(ctx context.Context, id string, deletedBy string) error {
	result := e.GetExecutor(ctx).
		Model(&postgresqlModel.ProductModel{}).
		Where("id = ?", id).
		Update("deleted_by", deletedBy)
	if result.Error != nil {
		return result.Error
	}

	if result.RowsAffected == 0 {
		return productDomain.ProductErrNotFound
	}

	return e.GetExecutor(ctx).Where("id = ?", id).Delete(&postgresqlModel.ProductModel{}).Error
}
```

---

## 3. Cross-Module, Security & Event Outbound Adapters

### 3.1 Cross-Module Adapter (`adapter/out/<provider>/<consumer>_<provider>_<operation>.go`)

Lives inside the **consumer** module (`internal/modules/order/adapter/out/product/order_product_getByID.go`), uses the `<Provider>Module<Operation>` naming exception with receiver `r`, and translates the provider's domain model into the consumer's lightweight domain projection:

```go
package product

import (
	context "context"

	orderDomain "example.com/app/internal/modules/order/domain"
	productDomain "example.com/app/internal/modules/product/domain"
)

// ============================================================================
// Types
// ============================================================================

type ProductModuleGetByID struct {
	productGetByID productDomain.ProductUsecaseGetByID
}

// ============================================================================
// Constructors
// ============================================================================

func NewProductModuleGetByID(productGetByID productDomain.ProductUsecaseGetByID) *ProductModuleGetByID {
	return &ProductModuleGetByID{productGetByID: productGetByID}
}

// ============================================================================
// Methods
// ============================================================================

func (r *ProductModuleGetByID) Execute(ctx context.Context, id string) (orderDomain.OrderProductInfo, error) {
	product, err := r.productGetByID.Execute(ctx, id)
	if err != nil {
		return orderDomain.OrderProductInfo{}, err
	}

	return orderDomain.OrderProductInfo{
		ID:    product.ID,
		Name:  product.Name,
		Price: product.Price,
	}, nil
}
```

### 3.2 Security Password Adapters (`adapter/out/password/<module>_password_{hasher,comparer}.go`)

```go
// internal/modules/user/adapter/out/password/user_password_hasher.go
package password

import (
	golangBcrypt "golang.org/x/crypto/bcrypt"
)

// ============================================================================
// Types
// ============================================================================

type UserPasswordHasher struct{}

// ============================================================================
// Constructors
// ============================================================================

func NewUserPasswordHasher() *UserPasswordHasher {
	return &UserPasswordHasher{}
}

// ============================================================================
// Methods
// ============================================================================

func (h *UserPasswordHasher) Execute(password string) (string, error) {
	hashed, err := golangBcrypt.GenerateFromPassword([]byte(password), golangBcrypt.DefaultCost)
	if err != nil {
		return "", err
	}

	return string(hashed), nil
}
```

```go
// internal/modules/user/adapter/out/password/user_password_comparer.go
package password

import (
	golangBcrypt "golang.org/x/crypto/bcrypt"
)

// ============================================================================
// Types
// ============================================================================

type UserPasswordComparer struct{}

// ============================================================================
// Constructors
// ============================================================================

func NewUserPasswordComparer() *UserPasswordComparer {
	return &UserPasswordComparer{}
}

// ============================================================================
// Methods
// ============================================================================

func (c *UserPasswordComparer) Execute(hashedPassword, password string) bool {
	return golangBcrypt.CompareHashAndPassword([]byte(hashedPassword), []byte(password)) == nil
}
```

### 3.3 Event Publisher Adapter (`adapter/out/eventLog/<module>_eventLog_publisher.go`)

```go
package eventLog

import (
	context "context"
	log "log"
	time "time"

	orderDomain "example.com/app/internal/modules/order/domain"
)

// ============================================================================
// Types
// ============================================================================

type OrderEventLogPublisher struct{}

// ============================================================================
// Constructors
// ============================================================================

func NewOrderEventLogPublisher() *OrderEventLogPublisher {
	return &OrderEventLogPublisher{}
}

// ============================================================================
// Methods
// ============================================================================

func (p *OrderEventLogPublisher) Execute(ctx context.Context, orderEvent orderDomain.OrderEvent) error {
	log.Printf("order event published: type=%s order_id=%s occurred_at=%s", orderEvent.Type, orderEvent.OrderID, orderEvent.OccurredAt.Format(time.RFC3339))
	return nil
}
```

---

## 4. Persistence Models, Migrations, Seeders & Config

### 4.1 GORM Persistence Models (`model/model_postgresql_<entity>.go`)

Keep one file per database table in `internal/infrastructure/postgresql/model/`. Embed `defaultModel.BaseModel` and `defaultModel.DeleteModel`, and define a singular `snake_case` table name:

```go
package model

import (
	defaultModel "example.com/app/internal/infrastructure/postgresql/model/default"
)

// ============================================================================
// Constants
// ============================================================================

const productTableName = "product"

// ============================================================================
// Types
// ============================================================================

type ProductModel struct {
	defaultModel.BaseModel
	defaultModel.DeleteModel

	Name        string `gorm:"column:name;type:varchar(255);not null"`
	Description string `gorm:"column:description;type:varchar(255)"`
	Price       int64  `gorm:"column:price;not null;default:0"`
}

// ============================================================================
// Methods
// ============================================================================

func (ProductModel) TableName() string {
	return productTableName
}

// ============================================================================
// Functions
// ============================================================================

func ProductTable() string {
	return productTableName
}
```

For parent-child aggregates (`model_postgresql_order.go` and `model_postgresql_orderItem.go`), declare the relation explicitly on the parent model:
```go
type OrderModel struct {
	defaultModel.BaseModel
	defaultModel.DeleteModel

	Name        string            `gorm:"column:name;type:varchar(255);not null"`
	Description string            `gorm:"column:description;type:varchar(255)"`
	UserID      string            `gorm:"column:user_id;type:uuid;not null;index"`
	Items       []*OrderItemModel `gorm:"foreignKey:OrderID;references:ID"`
}
```

### 4.2 Migrations & Deterministic Seeders (`migrate.go`, `seed.go`, `seed_postgresql_<module>.go`)

- Append every `&postgresqlModel.<Entity>Model{}` to `allModels()` in `internal/infrastructure/postgresql/migrate.go`.
- When adding a seeder in `internal/infrastructure/postgresql/seed/seed_postgresql_<module>.go`, assign fixed UUIDv4 primary keys so `db.Clauses(clause.OnConflict{UpdateAll: true}).Create(seed())` in `seed.go` upserts deterministically without duplicating rows on restart, then append `postgresqlSeed.Seed<Module>` to `allSeeds()`.

### 4.3 Config Schema Sync (`config_schema.go` & `.env.example`)

Whenever you add, rename, or remove a field in `internal/infrastructure/config/config_schema.go`, update `.env.example` in the same change with an empty key (`NEW_ENV_VAR=`)—never commit credentials or real values to `.env.example`.

---

## 5. Module Initializer & Bootstrap Wiring

### 5.1 Baseline CRUD Module `Init` (`product_module.go`)

Wire dependencies in clear comment blocks (`// Adapters Out - PostgreSQL`, `// Use Cases`, `// Adapters In - Fiber`), register static routes (`/paginated`) **before** parameterized routes (`/:id`), and return any use case port consumed cross-module:

```go
package product

import (
	fiber "github.com/gofiber/fiber/v3"
	gorm "gorm.io/gorm"

	productFiber "example.com/app/internal/modules/product/adapter/in/fiber"
	productPostgresql "example.com/app/internal/modules/product/adapter/out/postgresql"
	productUsecase "example.com/app/internal/modules/product/application"
	productDomain "example.com/app/internal/modules/product/domain"
	sharedPostgresql "example.com/app/internal/shared/adapter/out/postgresql"
)

// ============================================================================
// Functions
// ============================================================================

func Init(app *fiber.App, db *gorm.DB, authMiddleware fiber.Handler) productDomain.ProductUsecaseGetByID {
	// Adapters Out - PostgreSQL
	postgresql := sharedPostgresql.NewPostgresql(db)

	productPostgresqlCreate := productPostgresql.NewProductPostgresqlCreate(postgresql)
	productPostgresqlGetByID := productPostgresql.NewProductPostgresqlGetByID(postgresql)
	productPostgresqlGetPaginated := productPostgresql.NewProductPostgresqlGetPaginated(postgresql)
	productPostgresqlUpdate := productPostgresql.NewProductPostgresqlUpdate(postgresql)
	productPostgresqlDelete := productPostgresql.NewProductPostgresqlDelete(postgresql)

	// Use Cases
	productUsecaseCreate := productUsecase.NewProductUsecaseCreate(productPostgresqlCreate)
	productUsecaseGetByID := productUsecase.NewProductUsecaseGetByID(productPostgresqlGetByID)
	productUsecaseGetPaginated := productUsecase.NewProductUsecaseGetPaginated(productPostgresqlGetPaginated)
	productUsecaseUpdate := productUsecase.NewProductUsecaseUpdate(productPostgresqlUpdate, productPostgresqlGetByID)
	productUsecaseDelete := productUsecase.NewProductUsecaseDelete(productPostgresqlDelete, productPostgresqlGetByID)

	// Adapters In - Fiber
	productFiberCreate := productFiber.NewProductFiberCreate(productUsecaseCreate)
	productFiberGetByID := productFiber.NewProductFiberGetByID(productUsecaseGetByID)
	productFiberGetPaginated := productFiber.NewProductFiberGetPaginated(productUsecaseGetPaginated)
	productFiberUpdate := productFiber.NewProductFiberUpdate(productUsecaseUpdate)
	productFiberDelete := productFiber.NewProductFiberDelete(productUsecaseDelete)

	productRoutes := app.Group("/api/v1/product")
	productRoutes.Post("/", authMiddleware, productFiberCreate.Handle)
	productRoutes.Get("/paginated", productFiberGetPaginated.Handle)
	productRoutes.Get("/:id", productFiberGetByID.Handle)
	productRoutes.Put("/:id", authMiddleware, productFiberUpdate.Handle)
	productRoutes.Delete("/:id", authMiddleware, productFiberDelete.Handle)

	return productUsecaseGetByID
}
```

### 5.2 Aggregate + Transaction + Cross-Module `Init` (`order_module.go`)

```go
package order

import (
	fiber "github.com/gofiber/fiber/v3"
	gorm "gorm.io/gorm"

	orderFiber "example.com/app/internal/modules/order/adapter/in/fiber"
	orderEventLog "example.com/app/internal/modules/order/adapter/out/eventLog"
	orderPostgresql "example.com/app/internal/modules/order/adapter/out/postgresql"
	orderUsecase "example.com/app/internal/modules/order/application"
	orderDomain "example.com/app/internal/modules/order/domain"
	sharedPostgresql "example.com/app/internal/shared/adapter/out/postgresql"
)

// ============================================================================
// Functions
// ============================================================================

func Init(
	app *fiber.App,
	db *gorm.DB,
	userModuleGetByID orderDomain.UserModuleGetByID,
	productModuleGetByID orderDomain.ProductModuleGetByID,
	authMiddleware fiber.Handler,
) {
	// Adapters Out - PostgreSQL
	postgresql := sharedPostgresql.NewPostgresql(db)
	postgresqlTransaction := sharedPostgresql.NewPostgresqlTransaction(postgresql)

	orderCreatePostgres := orderPostgresql.NewOrderPostgresqlCreate(postgresql)
	orderCreateItemsPostgres := orderPostgresql.NewOrderItemPostgresqlCreateMultiple(postgresql)
	orderGetByIDPostgres := orderPostgresql.NewOrderPostgresqlGetByID(postgresql)
	orderGetPaginatedPostgres := orderPostgresql.NewOrderPostgresqlGetPaginated(postgresql)

	// Adapters Out - Event Log
	orderEventPublisher := orderEventLog.NewOrderEventLogPublisher()

	// Use Cases
	orderUsecaseCreate := orderUsecase.NewOrderUsecaseCreate(
		userModuleGetByID,
		productModuleGetByID,
		postgresqlTransaction,
		orderCreatePostgres,
		orderCreateItemsPostgres,
		orderEventPublisher,
	)
	orderUsecaseGetByID := orderUsecase.NewOrderUsecaseGetByID(orderGetByIDPostgres)
	orderUsecaseGetPaginated := orderUsecase.NewOrderUsecaseGetPaginated(orderGetPaginatedPostgres)

	// Adapters In - Fiber
	orderFiberCreate := orderFiber.NewOrderFiberCreate(orderUsecaseCreate)
	orderFiberGetByID := orderFiber.NewOrderFiberGetByID(orderUsecaseGetByID)
	orderFiberGetPaginated := orderFiber.NewOrderFiberGetPaginated(orderUsecaseGetPaginated)

	orderRoutes := app.Group("/api/v1/order")
	orderRoutes.Post("/", authMiddleware, orderFiberCreate.Handle)
	orderRoutes.Get("/paginated", orderFiberGetPaginated.Handle)
	orderRoutes.Get("/:id", authMiddleware, orderFiberGetByID.Handle)
}
```

### 5.3 Bootstrap Module Wiring (`internal/bootstrap/bootstrap_module_init.go`)

```go
package bootstrap

import (
	fiber "github.com/gofiber/fiber/v3"
	gorm "gorm.io/gorm"

	order "example.com/app/internal/modules/order"
	orderProduct "example.com/app/internal/modules/order/adapter/out/product"
	orderUser "example.com/app/internal/modules/order/adapter/out/user"
	product "example.com/app/internal/modules/product"
	user "example.com/app/internal/modules/user"
	sharedDomain "example.com/app/internal/shared/domain"
)

// ============================================================================
// Functions
// ============================================================================

func InitModules(app *fiber.App, db *gorm.DB, tokenService sharedDomain.TokenService, authMiddleware fiber.Handler) {
	userService := user.Init(app, db, tokenService)
	productService := product.Init(app, db, authMiddleware)

	userModuleGetByID := orderUser.NewUserModuleGetByID(userService)
	productModuleGetByID := orderProduct.NewProductModuleGetByID(productService)

	order.Init(app, db, userModuleGetByID, productModuleGetByID, authMiddleware)
}
```
