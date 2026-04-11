# RBAC Policy (admin/staff/customer)

## Roles
- `admin`: toàn quyền quản trị hệ thống.
- `staff`: vận hành catalog, xử lý đơn, tác vụ nội bộ.
- `customer`: duyệt sản phẩm, giỏ hàng, đặt hàng, đánh giá.

## Access Matrix (rút gọn)
- `/staff/**`: staff, admin
- `/store/profile/**`: customer, staff, admin
- `/store/cart/**`: customer, staff, admin
- `/store/checkout/**`: customer, staff, admin
- `/store/orders/**`: customer, staff, admin
- `/admin/**`: admin

## Nguyên tắc
- JWT phải chứa `roles` (array), có thể giữ `role` để tương thích ngược.
- Gateway là điểm enforce RBAC chuẩn.
