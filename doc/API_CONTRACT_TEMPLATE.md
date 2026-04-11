# Product Family API Contract Template

## REST Endpoints
- `GET /products/`
- `GET /products/{id}/`
- `POST /products/` (staff/admin)
- `PATCH /products/{id}/` (staff/admin)
- `DELETE /products/{id}/` (admin)

## Common Query Parameters
- `q`, `min_price`, `max_price`, `brand_id`, `ordering`

## Event Contracts
- `ProductCreated`
- `ProductUpdated`
- `ProductArchived`
- `StockAdjusted`

## Response Conventions
- JSON, mã lỗi nhất quán, pagination chuẩn DRF.
