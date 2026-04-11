# SLO/SLA Baseline for DDD Migration

## SLO đề xuất
- API Gateway availability >= 99.9%
- p95 latency:
  - Browse/list product <= 400ms
  - Checkout <= 800ms
- Auth token validation success rate >= 99.95%

## Error budget
- 5xx rate theo service < 0.5%
- Timeout downstream < 1%

## Chỉ số bắt buộc theo role
- `admin`: RBAC denial đúng policy
- `staff`: thao tác quản trị product/order thành công
- `customer`: browse/cart/checkout end-to-end ổn định

## SLA vận hành
- P1 (checkout down): xử lý ngay và rollback canary nếu cần
- P2 (một product-family service lỗi): cô lập service đó, fallback product-service
