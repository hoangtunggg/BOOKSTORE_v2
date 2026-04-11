# Kế hoạch chi tiết chuyển đổi hệ thống sang DDD chuyên nghiệp

**Ngày cập nhật:** 2026-04-11  
**Mục tiêu chính:**
1. Chuẩn hóa toàn bộ hệ thống theo DDD chuyên nghiệp.
2. Chuẩn hóa User thành 3 loại: `admin`, `staff`, `customer`.
3. Thiết kế lại Product theo mô hình **mỗi loại product là 1 service riêng**, tối thiểu 10 service.

---

## 1) Đánh giá hiện trạng nhanh

- Hệ thống đang theo hướng microservice, đã có các service cốt lõi: `auth-service`, `customer-service`, `staff-service`, `product-service`, `cart-service`, `order-service`, `api-gateway`, `ai-service`.
- Product hiện tại đang có dấu hiệu “mixed model”: vừa có `product-service` tổng, vừa có `laptop-service`, `mobile-service`.
- User bị tách theo service nghiệp vụ (`customer-service`, `staff-service`) thay vì một User Domain thống nhất có role rõ ràng.

**Kết luận:** cần tái cấu trúc theo Bounded Context + quyền truy cập nhất quán từ Auth/User Domain.

---

## 2) Kiến trúc đích (Target DDD Architecture)

## 2.1 Bounded Context đề xuất

- **Identity & Access Context**
  - Quản lý user, role, authn/authz, token, permission.
- **Catalog Context**
  - Quản lý danh mục ngành hàng, taxonomy, metadata chung cho product.
- **Product Family Contexts** (mỗi family = 1 microservice)
  - Mỗi service quản lý model nghiệp vụ riêng cho 1 nhóm sản phẩm.
- **Commerce Context**
  - Cart, Order, Payment (nếu có), Pricing rule.
- **Customer Engagement Context**
  - Review, Wishlist, Recommendation feed.

## 2.2 Nguyên tắc DDD bắt buộc

- Mỗi service có cấu trúc 4 lớp rõ ràng:
  - `domain/` (Entity, Value Object, Aggregate, Domain Service, Domain Event)
  - `application/` (UseCase/Command/Query Handler)
  - `infrastructure/` (ORM, repo impl, external client, message broker)
  - `interfaces/` hoặc `api/` (REST/gRPC controller, serializer)
- Aggregate root chịu trách nhiệm invariant.
- Không để business rule nằm trong controller/serializer.
- Giao tiếp liên service qua API contract + event integration (idempotent).

---

## 3) Thiết kế User Domain (3 loại user)

## 3.1 Mô hình user thống nhất

- Tạo `user-service` (hoặc mở rộng `auth-service` theo hướng Identity Service) làm nguồn sự thật cho user.
- User có role chuẩn:
  - `admin`: toàn quyền hệ thống, quản trị user/role/policy.
  - `staff`: vận hành nghiệp vụ (catalog, order processing, fulfillment theo policy).
  - `customer`: mua hàng, theo dõi đơn, review, wishlist.

## 3.2 Aggregate và quyền

- `User` (Aggregate Root)
  - `id`, `email`, `status`, `profile`, `roles[]`, `created_at`, `updated_at`
- `RoleAssignment` (Value/Entity tùy mô hình)
- `PermissionPolicy` (application/service-level)

**Domain rules chính:**
- Mỗi user bắt buộc có ít nhất 1 role.
- User `customer` không được truy cập endpoint quản trị.
- `staff` không được gán/thu hồi quyền `admin` trừ khi qua workflow do `admin` duyệt.

## 3.3 Migration dữ liệu user

1. Hợp nhất thông tin từ `customer-service` + `staff-service` vào user model chuẩn.
2. Mapping role:
   - user từ customer-service → `customer`
   - user từ staff-service → `staff`
   - seed thêm user quản trị mặc định → `admin`
3. Backfill `user_id` chuẩn cho `order`, `cart`, `review`.
4. Chạy dual-read/dual-write tạm thời trong giai đoạn chuyển đổi.

---

## 4) Chiến lược Product: hơn 10 loại, mỗi loại là 1 service

## 4.1 Danh sách service đề xuất (12 service)

1. `laptop-service`
2. `mobile-service`
3. `tablet-service`
4. `accessory-service`
5. `audio-service`
6. `camera-service`
7. `smartwatch-service`
8. `gaming-gear-service`
9. `appliance-service`
10. `network-device-service`
11. `office-device-service`
12. `storage-device-service`

> Có thể thay danh sách theo ngành hàng thực tế; yêu cầu tối thiểu là >10 service.

## 4.2 Product Meta/Catalog chung

Để tránh duplicate schema giữa 12 service:
- Tạo `catalog-service` quản lý:
  - ngành hàng (category tree)
  - brand
  - thuộc tính chuẩn theo ngành (`attribute definitions`)
  - taxonomy/versioning
- Product family service chỉ giữ:
  - aggregate riêng (spec nghiệp vụ đặc thù)
  - tồn kho/biến thể/price theo context
  - index để tìm kiếm nhanh

## 4.3 Giao tiếp giữa các service product

- `api-gateway` định tuyến theo product type.
- Chuẩn hóa contract:
  - `GET /products/{id}`
  - `GET /products?filters=...`
  - `POST /products` (staff/admin)
  - `PATCH /products/{id}`
- Phát event:
  - `ProductCreated`, `ProductUpdated`, `ProductArchived`, `StockAdjusted`.
- `order-service` chỉ dùng API/query model chuẩn, không phụ thuộc DB nội bộ product service.

---

## 5) Lộ trình triển khai theo phase

## Phase 0 - Governance & chuẩn kỹ thuật

- Chốt naming convention, code template DDD cho mọi service.
- Chốt policy authz theo role.
- Chốt API contract và versioning strategy.
- Thiết lập ADR (Architecture Decision Records) trong thư mục `doc/`.

**Deliverable:** template service DDD + checklist review.

## Phase 1 - Identity/User chuẩn DDD

- Tạo/chuẩn hóa `user-service`.
- Triển khai role model `admin/staff/customer`.
- Cập nhật `auth-service` phát hành JWT có claim role rõ ràng.
- Cập nhật `api-gateway` middleware RBAC.

**Deliverable:** đăng nhập + phân quyền chạy ổn định cho 3 role.

## Phase 2 - Catalog tách riêng

- Tạo `catalog-service` (category, brand, attribute definition).
- Đồng bộ dữ liệu product hiện tại sang catalog taxonomy.
- Cập nhật admin/staff UI flow (nếu có) để dùng metadata từ catalog.

**Deliverable:** taxonomy ngành hàng dùng chung toàn hệ thống.

## Phase 3 - Tách product thành >10 service

- Ưu tiên tách theo thứ tự traffic cao trước (ví dụ laptop, mobile, accessory).
- Mỗi lần tách 1-2 service, dùng strangler pattern:
  - route một phần sang service mới
  - shadow read kiểm tra dữ liệu
  - cutover hoàn toàn khi đạt tiêu chí
- Product-service cũ chuyển thành compatibility layer tạm.

**Deliverable:** tối thiểu 10 product service hoạt động độc lập.

## Phase 4 - Commerce integration

- Cập nhật `cart-service`, `order-service`, `ai-service` đọc dữ liệu qua contract mới.
- Tối ưu read model tổng hợp (product listing đa service).
- Bổ sung circuit breaker/retry/idempotency.

**Deliverable:** luồng browse → cart → order chạy xuyên suốt với kiến trúc mới.

## Phase 5 - Hardening & tối ưu vận hành

- Observability: trace ID xuyên gateway-service-service.
- Dashboard theo domain: auth error, order fail, stock drift.
- SLO/SLA và runbook xử lý sự cố.
- Loại bỏ hoàn toàn compatibility layer cũ.

**Deliverable:** hệ thống DDD production-ready.

---

## 6) Kế hoạch thay đổi API Gateway

- Bổ sung route namespace rõ theo bounded context.
- Áp RBAC theo claim role:
  - admin-only
  - staff+admin
  - customer-only
  - authenticated-user
- Thêm service registry/config map cho >10 product services.
- Thêm aggregator endpoint cho tìm kiếm đa ngành hàng.

---

## 7) Kế hoạch dữ liệu & migration

- Mỗi service có DB schema riêng (database per service).
- Thiết lập migration pipeline:
  1. schema create
  2. backfill
  3. consistency check
  4. cutover
  5. rollback plan
- Đảm bảo idempotent khi chạy lại migration.
- Không cho phép cross-service join trực tiếp ở DB.

---

## 8) Kế hoạch kiểm thử

- **Domain tests:** test business rule tại `domain/`.
- **Application tests:** test use case/handler.
- **Contract tests:** giữa gateway ↔ service, order ↔ product service.
- **Integration tests:** luồng end-to-end theo role (`admin`, `staff`, `customer`).
- **Data migration tests:** verify record count + checksum quan trọng.

Tiêu chí pass trước cutover:
- 100% luồng critical không lỗi.
- Role-based authorization đúng cho toàn bộ endpoint nhạy cảm.
- Sai lệch dữ liệu sau migration ở mức chấp nhận được theo tiêu chuẩn nội bộ.

---

## 9) Quản trị rủi ro

- **Rủi ro phân mảnh dữ liệu product:**
  - Giảm thiểu bằng catalog chuẩn + contract thống nhất + event schema registry.
- **Rủi ro tăng độ trễ do gọi nhiều service:**
  - Dùng read model tổng hợp + cache + async event.
- **Rủi ro role sai khi migrate user:**
  - Chạy dry-run mapping + audit log + rollback mapping script.
- **Rủi ro downtime:**
  - Triển khai canary + blue/green cho các service trọng yếu.

---

## 10) Checklist triển khai thực tế

- [ ] Chốt bounded contexts và ownership theo team.
- [ ] Chuẩn hóa DDD template cho tất cả service.
- [ ] Hoàn thành user role model 3 loại và RBAC gateway.
- [ ] Dựng `catalog-service`.
- [ ] Tách lần lượt >10 product services.
- [ ] Cập nhật cart/order/ai dùng contract mới.
- [ ] Hoàn tất test + observability + rollback runbook.
- [ ] Decommission product-service cũ.

---

## 11) Đề xuất thứ tự ưu tiên thực thi ngay

1. Hoàn thiện `user-service` + RBAC (nền tảng bảo mật).
2. Dựng `catalog-service` để thống nhất taxonomy/attributes.
3. Tách 3 product service đầu tiên (laptop/mobile/accessory) làm mẫu chuẩn.
4. Nhân rộng sang các product service còn lại cho đến khi >10.
5. Hoàn thiện tích hợp commerce + hardening production.

---

## 12) Kết quả kỳ vọng

Khi hoàn thành kế hoạch này, hệ thống sẽ đạt:
- DDD rõ ràng, mỗi domain có ranh giới và trách nhiệm cụ thể.
- User thống nhất theo 3 role `admin/staff/customer` với kiểm soát truy cập chuẩn hóa.
- Năng lực mở rộng sản phẩm mạnh: mỗi ngành hàng/product type là 1 service độc lập, dễ scale và phát triển song song.
