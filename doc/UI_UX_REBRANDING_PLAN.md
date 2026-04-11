# Kế hoạch cập nhật giao diện hệ thống (Rebranding + Unified Theme)

**Ngày cập nhật:** 2026-04-11  
**Phạm vi:** Toàn bộ giao diện người dùng (`store`) và quản trị (`staff`) qua `api-gateway/app/templates/`.

---

## 1) Mục tiêu kinh doanh và UX

- Đổi nhận diện thương hiệu để hiện đại, dễ nhớ, tăng mức độ tin tưởng.
- Làm màu sắc nổi bật hơn nhưng vẫn dễ đọc, thân thiện với hành vi mua sắm.
- Đồng bộ toàn bộ giao diện theo một chủ đề duy nhất (store + staff), tránh rời rạc.
- Tăng khả năng chuyển đổi ở các trang quan trọng: Home, Products, Product Detail, Cart, Checkout, Login/Register.

---

## 2) Đề xuất tên thương hiệu mới

## 2.1 Tên đề xuất

- **NovaMart** (đề xuất chính)
  - Ý nghĩa: hiện đại, đa ngành hàng, mở rộng tốt cho e-commerce tổng hợp.

## 2.2 Quy chuẩn dùng tên

- Store: `NovaMart`  
- Staff/Admin: `NovaMart Control Center`  
- Footer + metadata + title đồng bộ cùng một tên.

---

## 3) Design System thống nhất

## 3.1 Màu sắc chủ đề (đề xuất)

- `--brand-primary`: `#7C3AED` (tím hiện đại)
- `--brand-secondary`: `#EC4899` (hồng magenta tạo điểm nhấn)
- `--brand-accent`: `#06B6D4` (cyan cho cảm giác công nghệ)
- `--surface-bg`: `#F8FAFC`
- `--surface-card`: `#FFFFFF`
- `--text-primary`: `#0F172A`
- `--text-muted`: `#64748B`
- `--success`: `#10B981`
- `--warning`: `#F59E0B`
- `--danger`: `#EF4444`

## 3.2 Gradient thương hiệu

- Hero/CTA: `linear-gradient(135deg, #7C3AED 0%, #EC4899 55%, #06B6D4 100%)`

## 3.3 Typography

- Font chính: `Inter` (giữ nguyên để giảm rủi ro)
- Scale:
  - H1: 40–48
  - H2: 30–36
  - Body: 16
  - Caption: 12–14

## 3.4 UI tokens dùng chung

- Border radius chuẩn: 10 / 14 / 18
- Shadow chuẩn card: `0 12px 36px rgba(15, 23, 42, 0.12)`
- Transition chuẩn: `0.25s ease`
- Button chuẩn:
  - Primary gradient
  - Secondary outline
  - Hover có nâng nhẹ + bóng

---

## 4) Inventory các giao diện cần chỉnh sửa

## 4.1 Store (khách hàng)

- `store_base.html` (gốc theme)
- `store_home.html`
- `store_products.html`
- `store_product_detail.html`
- `store_cart.html`
- `store_orders.html`
- `store_order_detail.html`
- `store_profile.html`
- `store_login.html`
- `store_register.html`
- `store_ai_chat.html`
- `store_laptops.html` / `store_mobiles.html` (route tương thích)

## 4.2 Staff/Admin

- `staff_base.html` (gốc dashboard theme)
- `staff_dashboard.html`
- `staff_laptops.html`
- `staff_laptop_form.html`
- `staff_mobiles.html`
- `staff_mobile_form.html`
- `staff_orders.html`
- `staff_login.html`

---

## 5) Chiến lược triển khai kỹ thuật

## 5.1 Tách style dùng chung

Hiện CSS inline ở `store_base.html` và `staff_base.html`. Cần:

1. Tạo file CSS dùng chung (ví dụ):
   - `api-gateway/app/static/css/theme.css`
   - `api-gateway/app/static/css/store.css`
   - `api-gateway/app/static/css/staff.css`
2. Chuyển toàn bộ token màu, button, card, form, badge về file chung.
3. Template chỉ giữ cấu trúc + class.

## 5.2 Chuẩn hóa component

- Navbar, Footer, Product Card, Filter Panel, Alert, Modal, Table, Form Input dùng cùng class design system.
- Đồng bộ icon style (`bootstrap-icons`), spacing, border-radius.

## 5.3 Chuẩn hóa thông điệp thương hiệu

- Đổi toàn bộ text cũ `TechStore` sang `NovaMart`.
- Đồng bộ tagline:
  - "Mua sắm đa ngành hàng, trải nghiệm hiện đại mỗi ngày".

---

## 6) Lộ trình triển khai theo phase

## Phase 1: Foundation Theme

- Thiết lập màu + token + typography dùng chung.
- Cập nhật `store_base.html` và `staff_base.html`.
- Đổi tên thương hiệu toàn cục.

**Kết quả:** 2 layout gốc thống nhất phong cách.

## Phase 2: Store Experience

- Cập nhật Home, Products, Product Detail, Cart, Checkout flow.
- Tối ưu CTA và hierarchy (nút mua, giá, ưu đãi, trust badges).
- Nâng chất lượng hình ảnh hiển thị + fallback ảnh đồng bộ.

**Kết quả:** giao diện khách hàng hấp dẫn hơn, tập trung chuyển đổi.

## Phase 3: Staff/Admin Experience

- Đồng bộ dashboard quản trị với cùng system token.
- Cải thiện table readability, form edit/add, trạng thái đơn hàng.

**Kết quả:** nội bộ vận hành nhanh, ít lỗi thao tác hơn.

## Phase 4: QA + Polish

- Cross-page visual QA, responsive QA, dark spots UI.
- Sửa inconsistency nhỏ (spacing, màu, cỡ chữ, hover/focus states).

---

## 7) Checklist đồng bộ giao diện (Definition of Done)

- [ ] 100% màn hình store/staff dùng chung token màu.
- [ ] Không còn tên thương hiệu cũ trong title/navbar/footer/messages chính.
- [ ] Button primary/secondary thống nhất behavior.
- [ ] Form input + table + badge có style nhất quán.
- [ ] Tất cả trang chính responsive tốt ở mobile/tablet/desktop.
- [ ] Ảnh sản phẩm hiển thị rõ, fallback đồng bộ.
- [ ] Không có lỗi template/render sau khi đổi style.

---

## 8) Tiêu chí đánh giá hiệu quả sau cập nhật

- Tỷ lệ click CTA tại Home/Products tăng.
- Thời gian ở lại trang sản phẩm tăng.
- Tỷ lệ bỏ giỏ hàng giảm.
- Staff thao tác quản trị (thêm/sửa sản phẩm, xử lý đơn) nhanh hơn.

---

## 9) Rủi ro và phương án giảm thiểu

- **Rủi ro:** sửa trực tiếp nhiều template gây lệch style.  
  **Giảm thiểu:** đi theo base-layout trước, sau đó rollout theo nhóm trang.

- **Rủi ro:** màu bắt mắt nhưng giảm khả năng đọc.  
  **Giảm thiểu:** kiểm tra contrast theo WCAG (đặc biệt text trên gradient).

- **Rủi ro:** ảnh nặng làm chậm tải trang.  
  **Giảm thiểu:** dùng ảnh có tham số tối ưu kích thước/chất lượng, lazy-load khi cần.

---

## 10) Kế hoạch thực thi ngay (đề xuất thứ tự)

1. Chốt brand mới: **NovaMart**.
2. Tạo `theme.css` + chuẩn token.
3. Refactor `store_base.html` + `staff_base.html`.
4. Rollout lần lượt: Home → Products → Product Detail → Cart/Checkout.
5. Rollout toàn bộ staff pages.
6. QA tổng và tinh chỉnh cuối.
