#!/usr/bin/env python3
import json
import random
import urllib.error
import urllib.parse
import urllib.request


BASE_URLS = {
    "api_gateway": "http://localhost:8000",
    "customer": "http://localhost:8001",
    "staff": "http://localhost:8002",
    "product": "http://localhost:8003",
    "cart": "http://localhost:8005",
    "order": "http://localhost:8006",
    "auth": "http://localhost:8007",
}


HIGH_QUALITY_IMAGES = [
    "https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?w=1600&auto=format&fit=crop&q=85",
    "https://images.unsplash.com/photo-1498050108023-c5249f4df085?w=1600&auto=format&fit=crop&q=85",
    "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=1600&auto=format&fit=crop&q=85",
    "https://images.unsplash.com/photo-1542831371-29b0f74f9713?w=1600&auto=format&fit=crop&q=85",
    "https://images.unsplash.com/photo-1546868871-7041f2a55e12?w=1600&auto=format&fit=crop&q=85",
    "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=1600&auto=format&fit=crop&q=85",
    "https://images.unsplash.com/photo-1491933382434-500287f9b54b?w=1600&auto=format&fit=crop&q=85",
    "https://images.unsplash.com/photo-1512436991641-6745cdb1723f?w=1600&auto=format&fit=crop&q=85",
    "https://images.unsplash.com/photo-1484704849700-f032a568e944?w=1600&auto=format&fit=crop&q=85",
    "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=1600&auto=format&fit=crop&q=85",
    "https://images.unsplash.com/photo-1593642634315-48f5414c3ad9?w=1600&auto=format&fit=crop&q=85",
    "https://images.unsplash.com/photo-1580910051074-3eb694886505?w=1600&auto=format&fit=crop&q=85",
]


def request_json(method, url, payload=None):
    data = None
    headers = {"Content-Type": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = resp.read().decode("utf-8")
            return resp.getcode(), json.loads(body) if body else {}
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8")
        try:
            parsed = json.loads(body) if body else {}
        except json.JSONDecodeError:
            parsed = {"error": body}
        return e.code, parsed


def request_paginated_list(url):
    results = []
    next_url = url
    while next_url:
        code, data = request_json("GET", next_url)
        if code != 200:
            raise RuntimeError(f"Cannot fetch paginated data: {code} {data}")
        if isinstance(data, dict) and "results" in data:
            results.extend(data["results"])
            next_url = data.get("next")
        else:
            if isinstance(data, list):
                results.extend(data)
            next_url = None
    return results


def ensure_service_health():
    checks = [
        ("api_gateway", "/health/"),
        ("customer", "/customers/"),
        ("staff", "/staff/"),
        ("product", "/products/?limit=1"),
        ("cart", "/carts/999999/"),
        ("order", "/orders/"),
    ]
    for service, path in checks:
        code, _ = request_json("GET", f"{BASE_URLS[service]}{path}")
        if code >= 500:
            raise RuntimeError(f"Service not ready: {service} returned {code}")


def get_list(service, path):
    code, data = request_json("GET", f"{BASE_URLS[service]}{path}")
    if code != 200:
        raise RuntimeError(f"Cannot list {service} from {path}: {code} {data}")
    return data


def find_by_email(service, path, email):
    data = get_list(service, path)
    for item in data:
        if item.get("email") == email:
            return item
    return None


def ensure_customer(payload):
    existing = find_by_email("customer", "/customers/", payload["email"])
    if existing:
        request_json("PATCH", f"{BASE_URLS['customer']}/customers/{existing['id']}/", {
            "name": payload["name"],
            "phone": payload["phone"],
            "address": payload["address"],
            "password": payload["password"],
        })
        return existing["id"]

    code, data = request_json("POST", f"{BASE_URLS['customer']}/customers/", payload)
    if code not in (200, 201):
        raise RuntimeError(f"Cannot create customer {payload['email']}: {code} {data}")
    return data["id"]


def ensure_staff(payload):
    existing = find_by_email("staff", "/staff/", payload["email"])
    if existing:
        request_json("PATCH", f"{BASE_URLS['staff']}/staff/{existing['id']}/", {
            "name": payload["name"],
            "phone": payload["phone"],
            "role": payload["role"],
            "password": payload["password"],
            "is_active": True,
        })
        return existing["id"]

    code, data = request_json("POST", f"{BASE_URLS['staff']}/staff/", payload)
    if code not in (200, 201):
        raise RuntimeError(f"Cannot create staff {payload['email']}: {code} {data}")
    return data["id"]


def ensure_auth_user(email, password, role):
    code, data = request_json("POST", f"{BASE_URLS['auth']}/auth/register/", {
        "email": email,
        "password": password,
        "role": role,
    })
    if code in (200, 201):
        return
    if code == 400 and "already" in str(data).lower():
        return
    raise RuntimeError(f"Cannot ensure auth user {email}: {code} {data}")


def get_categories():
    return request_paginated_list(f"{BASE_URLS['product']}/categories/?limit=200")


def get_category_tree():
    code, data = request_json("GET", f"{BASE_URLS['product']}/categories/tree/")
    if code != 200:
        raise RuntimeError(f"Cannot fetch category tree: {code} {data}")
    return data


def flatten_leaf_categories(nodes):
    leafs = []
    for node in nodes:
        children = node.get("children", [])
        if children:
            leafs.extend(flatten_leaf_categories(children))
        else:
            leafs.append(node)
    return leafs


def get_brands():
    return request_paginated_list(f"{BASE_URLS['product']}/brands/?limit=200")


def get_products(limit=50):
    return request_paginated_list(f"{BASE_URLS['product']}/products/?status=active&limit={limit}")


def get_product_images(product_id):
    try:
        return request_paginated_list(
            f"{BASE_URLS['product']}/product-images/?product={product_id}&limit=50"
        )
    except RuntimeError:
        return []


def ensure_product_image(product):
    existing = get_product_images(product["id"])
    if existing:
        return

    image_url = HIGH_QUALITY_IMAGES[product["id"] % len(HIGH_QUALITY_IMAGES)]
    payload = {
        "product": product["id"],
        "image_url": image_url,
        "alt_text": f"{product.get('name', 'Product')} image",
        "is_primary": True,
        "sort_order": 1,
    }
    code, data = request_json("POST", f"{BASE_URLS['product']}/product-images/", payload)
    if code not in (200, 201):
        raise RuntimeError(f"Cannot create image for product {product['id']}: {code} {data}")


def ensure_product_image_quality(product):
    image_url = HIGH_QUALITY_IMAGES[product["id"] % len(HIGH_QUALITY_IMAGES)]
    existing = get_product_images(product["id"])
    if not existing:
        ensure_product_image(product)
        return

    primary = next((img for img in existing if img.get("is_primary")), existing[0])
    payload = {
        "product": product["id"],
        "image_url": image_url,
        "alt_text": f"{product.get('name', 'Product')} image",
        "is_primary": True,
        "sort_order": 1,
    }
    code, data = request_json("PATCH", f"{BASE_URLS['product']}/product-images/{primary['id']}/", payload)
    if code not in (200, 201):
        raise RuntimeError(f"Cannot improve image for product {product['id']}: {code} {data}")


def ensure_base_categories_and_brands():
    categories = get_categories()
    brands = get_brands()

    if not categories:
        root_payload = {
            "name": "Hàng tiêu dùng",
            "slug": "hang-tieu-dung-seed",
            "icon": "fa-box",
            "is_active": True,
            "sort_order": 1,
        }
        code, data = request_json("POST", f"{BASE_URLS['product']}/categories/", root_payload)
        if code not in (200, 201):
            raise RuntimeError(f"Cannot create root category: {code} {data}")
        root_id = data["id"]

        leaf_names = [
            ("Điện tử", "dien-tu-seed"),
            ("Gia dụng", "gia-dung-seed"),
            ("Thời trang", "thoi-trang-seed"),
            ("Mẹ & Bé", "me-va-be-seed"),
        ]
        for idx, (name, slug) in enumerate(leaf_names, start=1):
            payload = {
                "name": name,
                "slug": slug,
                "parent": root_id,
                "icon": "fa-tag",
                "is_active": True,
                "sort_order": idx,
            }
            code, data = request_json("POST", f"{BASE_URLS['product']}/categories/", payload)
            if code not in (200, 201):
                raise RuntimeError(f"Cannot create leaf category {name}: {code} {data}")
        categories = get_categories()

    if not brands:
        for idx, name in enumerate(["TechMaster", "HomePro", "FashionHub", "BabyCare"], start=1):
            payload = {
                "name": name,
                "slug": f"{name.lower()}-seed",
                "is_active": True,
                "sort_order": idx,
            }
            code, data = request_json("POST", f"{BASE_URLS['product']}/brands/", payload)
            if code not in (200, 201):
                raise RuntimeError(f"Cannot create brand {name}: {code} {data}")
        brands = get_brands()

    return categories, brands


def ensure_minimum_catalog(min_products=8):
    products = get_products(limit=200)
    if len(products) >= min_products:
        return products

    categories, brands = ensure_base_categories_and_brands()
    if not categories:
        raise RuntimeError("No categories found in product-service")
    if not brands:
        raise RuntimeError("No brands found in product-service")

    tree = get_category_tree()
    candidate_categories = flatten_leaf_categories(tree)
    if not candidate_categories:
        candidate_categories = [c for c in categories if c.get("level", 0) > 0] or categories
    products_by_category = {}
    for p in products:
        cid = p.get("category")
        products_by_category[cid] = products_by_category.get(cid, 0) + 1

    seq = len(products) + 1
    for category in candidate_categories:
        cid = category["id"]
        existing_count = products_by_category.get(cid, 0)
        # Ensure each leaf category has at least 2 products
        need = max(0, 2 - existing_count)
        for _ in range(need):
            brand = brands[(seq - 1) % len(brands)]
            payload = {
                "vendor_id": 1,
                "category": cid,
                "brand": brand["id"],
                "name": f"{category['name']} - Seed {seq}",
                "slug": f"seed-{cid}-{seq}",
                "description": f"Sản phẩm seed cho ngành hàng {category['name']} (#{seq}).",
                "short_description": f"Seed cho {category['name']}",
                "base_price": 150000 + seq * 25000,
                "sale_price": 130000 + seq * 20000,
                "stock": 30 + (seq % 20),
                "sku": f"SEED-{cid}-{seq:04d}",
                "status": "active",
                "is_featured": seq % 5 == 0,
            }
            code, data = request_json("POST", f"{BASE_URLS['product']}/products/", payload)
            if code in (200, 201):
                products_by_category[cid] = products_by_category.get(cid, 0) + 1
                seq += 1
                continue
            if code == 400 and "slug" in str(data).lower():
                seq += 1
                continue
            raise RuntimeError(f"Cannot create seed product for category {cid}: {code} {data}")

    products = get_products(limit=500)

    # Ensure global minimum as fallback
    if len(products) < min_products:
        needed = min_products - len(products)
        for idx in range(needed):
            category = candidate_categories[idx % len(candidate_categories)]
            brand = brands[idx % len(brands)]
            payload = {
                "vendor_id": 1,
                "category": category["id"],
                "brand": brand["id"],
                "name": f"Seed Product Extra {idx + 1}",
                "slug": f"seed-extra-{idx + 1}-{random.randint(1000,9999)}",
                "description": f"Auto-generated extra seed product {idx + 1}.",
                "short_description": "Extra seed product",
                "base_price": 100000 + idx * 10000,
                "sale_price": 90000 + idx * 9000,
                "stock": 50 + idx,
                "sku": f"SEED-EXTRA-{idx + 1:04d}",
                "status": "active",
                "is_featured": False,
            }
            request_json("POST", f"{BASE_URLS['product']}/products/", payload)
        products = get_products(limit=500)

    return products


def clear_cart(customer_id):
    request_json("DELETE", f"{BASE_URLS['cart']}/carts/{customer_id}/clear/")


def add_cart_item(customer_id, product_id, quantity):
    code, data = request_json("POST", f"{BASE_URLS['cart']}/cart-items/", {
        "customer_id": customer_id,
        "product_id": product_id,
        "quantity": quantity,
    })
    if code not in (200, 201):
        raise RuntimeError(f"Cannot add cart item: {code} {data}")


def create_order(customer_id, shipping_address, payment_method, note, items):
    code, data = request_json("POST", f"{BASE_URLS['order']}/orders/", {
        "customer_id": customer_id,
        "shipping_address": shipping_address,
        "payment_method": payment_method,
        "note": note,
        "items": items,
    })
    if code not in (200, 201):
        raise RuntimeError(f"Cannot create order: {code} {data}")
    return data


def update_order_status(order_id, status_value):
    code, data = request_json("PATCH", f"{BASE_URLS['order']}/orders/{order_id}/", {"status": status_value})
    if code != 200:
        raise RuntimeError(f"Cannot update order {order_id}: {code} {data}")


def ensure_orders_for_customer(customer_id, products):
    code, existing = request_json("GET", f"{BASE_URLS['order']}/orders/customer/{customer_id}/")
    if code != 200:
        raise RuntimeError(f"Cannot fetch customer orders: {code} {existing}")
    if len(existing) >= 4:
        return existing

    scenarios = [
        {
            "payment_method": "cod",
            "note": "Seed order: pending",
            "status": "pending",
            "items": [
                {"product_id": products[0]["id"], "quantity": 1},
                {"product_id": products[1]["id"], "quantity": 1},
            ],
        },
        {
            "payment_method": "bank_transfer",
            "note": "Seed order: confirmed",
            "status": "confirmed",
            "items": [{"product_id": products[2]["id"], "quantity": 1}],
        },
        {
            "payment_method": "e_wallet",
            "note": "Seed order: shipping",
            "status": "shipping",
            "items": [{"product_id": products[3]["id"], "quantity": 2}],
        },
        {
            "payment_method": "cod",
            "note": "Seed order: delivered",
            "status": "delivered",
            "items": [{"product_id": products[4]["id"], "quantity": 1}],
        },
    ]

    created = []
    for s in scenarios:
        order = create_order(
            customer_id=customer_id,
            shipping_address="123 Test Street, District 1, Ho Chi Minh City",
            payment_method=s["payment_method"],
            note=s["note"],
            items=s["items"],
        )
        if s["status"] != "pending":
            update_order_status(order["id"], s["status"])
        created.append(order)
    return created


def seed():
    ensure_service_health()
    products = ensure_minimum_catalog(min_products=40)

    customers = [
        {
            "name": "Test Customer 01",
            "email": "customer1@test.local",
            "password": "Pass@123456",
            "phone": "0901000001",
            "address": "123 Nguyen Hue, District 1, HCMC",
        },
        {
            "name": "Test Customer 02",
            "email": "customer2@test.local",
            "password": "Pass@123456",
            "phone": "0901000002",
            "address": "45 Tran Hung Dao, District 5, HCMC",
        },
    ]

    staffs = [
        {
            "name": "Sales Staff",
            "email": "sales@test.local",
            "password": "Pass@123456",
            "role": "sales",
            "phone": "0902000001",
        },
        {
            "name": "Warehouse Staff",
            "email": "warehouse@test.local",
            "password": "Pass@123456",
            "role": "warehouse",
            "phone": "0902000002",
        },
        {
            "name": "Admin Staff",
            "email": "admin@test.local",
            "password": "Pass@123456",
            "role": "admin",
            "phone": "0902000003",
        },
    ]

    customer_ids = []
    for c in customers:
        cid = ensure_customer(c)
        ensure_auth_user(c["email"], c["password"], "customer")
        customer_ids.append(cid)

    for s in staffs:
        ensure_staff(s)
        ensure_auth_user(s["email"], s["password"], "staff")

    cart_customer = customer_ids[1]
    clear_cart(cart_customer)
    add_cart_item(cart_customer, products[5]["id"], 1)
    add_cart_item(cart_customer, products[6]["id"], 2)

    order_customer = customer_ids[0]
    ensure_orders_for_customer(order_customer, products)

    # Ensure every product has at least one clear image
    for product in products:
        ensure_product_image(product)
        ensure_product_image_quality(product)

    print("Seed completed successfully.")
    print("Customer accounts:")
    print("  - customer1@test.local / Pass@123456  (has multiple orders)")
    print("  - customer2@test.local / Pass@123456  (has cart items)")
    print("Staff accounts:")
    print("  - sales@test.local / Pass@123456")
    print("  - warehouse@test.local / Pass@123456")
    print("  - admin@test.local / Pass@123456")


if __name__ == "__main__":
    seed()
