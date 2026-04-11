# Kế hoạch cập nhật giao diện hệ thống (Dark Marketplace Theme)

**Ngày cập nhật:** 2026-04-11  
**Phạm vi:** Toàn bộ giao diện người dùng (`store`) và quản trị (`staff`) qua `api-gateway/app/templates/`.

---

## 1) Mục tiêu kinh doanh và UX

- Chuyển giao diện sang phong cách marketplace hiện đại, dày thông tin, tập trung chuyển đổi (lấy cảm hứng từ các sàn TMĐT lớn).
- Dùng tông tối bắt mắt, không dùng tông cam làm chủ đạo.
- Đồng bộ toàn bộ giao diện theo một chủ đề duy nhất (store + staff), tránh rời rạc.
- Tăng khả năng chuyển đổi ở các trang quan trọng: Home, Products, Product Detail, Cart, Checkout, Login/Register.
- Nâng mức nhận diện bằng danh mục dạng icon bắt mắt + banner lớn giàu thị giác.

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

## 3) Design System thống nhất (Dark + High Contrast)

## 3.1 Màu sắc chủ đề (không dùng cam)

- `--brand-primary`: `#7C3AED` (tím neon)
- `--brand-secondary`: `#06B6D4` (cyan sáng)
- `--brand-accent`: `#EC4899` (magenta highlight)
- `--surface-bg`: `#0B1020` (nền tối chính)
- `--surface-elevated`: `#11182D`
- `--surface-card`: `#161F38`
- `--text-primary`: `#F8FAFC`
- `--text-muted`: `#94A3B8`
- `--border-soft`: `#24314F`
- `--success`: `#10B981`
- `--warning`: `#EAB308` (vàng, không cam)
- `--danger`: `#F43F5E`

## 3.2 Gradient thương hiệu

- Hero/CTA: `linear-gradient(135deg, #7C3AED 0%, #06B6D4 55%, #EC4899 100%)`
- Banner phụ: `linear-gradient(135deg, #11182D 0%, #1D2A4A 100%)`

## 3.3 Typography

- Font chính: `Inter` (giữ nguyên để giảm rủi ro)
- Scale:
  - H1: 40–48
  - H2: 30–36
  - Body: 16
  - Caption: 12–14

## 3.4 UI tokens dùng chung

- Border radius chuẩn: 10 / 14 / 18
- Shadow chuẩn card: `0 16px 40px rgba(2, 6, 23, 0.45)`
- Transition chuẩn: `0.25s ease`
- Button chuẩn:
  - Primary gradient (tím/cyan/magenta)
  - Secondary outline (nền tối + viền sáng)
  - Hover có nâng nhẹ + bóng
- Danh mục chuẩn:
  - Icon tròn/bo góc, màu nền gradient nhẹ
  - Label ngắn, dễ quét nhanh
- Banner chuẩn:
  - Hero banner + 2-4 mini banner theo campaign
  - Có CTA rõ ràng (Mua ngay / Xem ưu đãi)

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
- Bổ sung cụm component marketplace:
  - `category-icon-grid`
  - `campaign-banner`
  - `flash-sale-strip`
  - `quick-filter-chip`

## 5.3 Chuẩn hóa thông điệp thương hiệu

- Đổi toàn bộ text cũ `TechStore` sang `NovaMart`.
- Đồng bộ tagline:
  - "Mua sắm đa ngành hàng, trải nghiệm hiện đại mỗi ngày".
- Lưu ý định hướng:
  - Chỉ lấy cảm hứng bố cục marketplace, không sao chép 1:1 giao diện của bất kỳ thương hiệu cụ thể nào.

---

## 6) Lộ trình triển khai theo phase

## Phase 1: Foundation Theme (Dark)

- Thiết lập màu + token + typography dùng chung theo tông tối.
- Cập nhật `store_base.html` và `staff_base.html`.
- Đổi tên thương hiệu toàn cục.

**Kết quả:** 2 layout gốc thống nhất phong cách.

## Phase 2: Store Experience (Marketplace)

- Cập nhật Home, Products, Product Detail, Cart, Checkout flow.
- Triển khai cụm danh mục bằng icon bắt mắt (grid 8-12 mục ở Home).
- Triển khai hero banner lớn + mini banner campaign.
- Tối ưu CTA và hierarchy (nút mua, giá, ưu đãi, trust badges).
- Nâng chất lượng hình ảnh hiển thị + fallback ảnh đồng bộ.

**Kết quả:** giao diện khách hàng hấp dẫn hơn, tập trung chuyển đổi.

## Phase 3: Staff/Admin Experience

- Đồng bộ dashboard quản trị với cùng system token tông tối.
- Cải thiện table readability, form edit/add, trạng thái đơn hàng.

**Kết quả:** nội bộ vận hành nhanh, ít lỗi thao tác hơn.

## Phase 4: QA + Polish

- Cross-page visual QA, responsive QA, dark mode consistency.
- Sửa inconsistency nhỏ (spacing, màu, cỡ chữ, hover/focus states).

---

## 7) Checklist đồng bộ giao diện (Definition of Done)

- [ ] 100% màn hình store/staff dùng chung token màu.
- [ ] Không còn tên thương hiệu cũ trong title/navbar/footer/messages chính.
- [ ] Button primary/secondary thống nhất behavior.
- [ ] Form input + table + badge có style nhất quán.
- [ ] Không có thành phần chủ đạo dùng tông cam.
- [ ] Home có category icon grid bắt mắt (đủ icon + label + hover state).
- [ ] Home có hero banner + mini banner campaign rõ CTA.
- [ ] Tất cả trang chính responsive tốt ở mobile/tablet/desktop.
- [ ] Ảnh sản phẩm hiển thị rõ, fallback đồng bộ.
- [ ] Không có lỗi template/render sau khi đổi style.

---

## 8) Tiêu chí đánh giá hiệu quả sau cập nhật

- Tỷ lệ click CTA tại Home/Products tăng.
- Tỷ lệ click vào khối danh mục icon tăng.
- Tỷ lệ click banner campaign tăng.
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

- **Rủi ro:** giao diện giống quá mức với nền tảng cụ thể.  
  **Giảm thiểu:** chỉ áp dụng pattern chung của marketplace, giữ nhận diện NovaMart riêng.

---

## 10) Kế hoạch thực thi ngay (đề xuất thứ tự)

1. Chốt hướng visual: **Dark Marketplace NovaMart** (không cam).
2. Cập nhật token màu tối trong `theme.css`.
3. Refactor `store_base.html` + `staff_base.html` theo dark layout.
4. Triển khai Home mới: hero banner + mini banner + category icon grid.
5. Rollout tiếp: Products → Product Detail → Cart/Checkout.
6. Rollout toàn bộ staff pages cùng tông tối.
7. QA tổng + tối ưu responsive + polish cuối.
