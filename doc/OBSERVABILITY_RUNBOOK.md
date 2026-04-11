# Observability Runbook (DDD)

## Mục tiêu
- Theo dõi xuyên suốt request qua `api-gateway -> downstream services`.
- Phát hiện nhanh lỗi auth, order, stock drift.

## Chuẩn bắt buộc
- Mọi service log `trace_id`, `service_name`, `path`, `status_code`, `latency_ms`.
- Gateway truyền `X-Trace-Id` cho downstream.
- Health endpoint: `/health/` cho từng service.

## Dashboard tối thiểu
- Auth: tỷ lệ `401/403`, login fail rate.
- Commerce: checkout fail rate, order creation latency.
- Product family: tỷ lệ timeout/5xx theo service.

## Quy trình sự cố
1. Xác định `trace_id` từ gateway log.
2. Truy vết qua log các service liên quan.
3. Khoanh vùng domain lỗi (identity/catalog/product/commerce).
4. Áp rollback theo feature flag (`ENABLE_*_SERVICE=false`) nếu lỗi do strangler route.

## Rollback nhanh
- Tắt route canary ở gateway env:
  - `ENABLE_LAPTOP_SERVICE=false`
  - `ENABLE_MOBILE_SERVICE=false`
- Redeploy `api-gateway`.
