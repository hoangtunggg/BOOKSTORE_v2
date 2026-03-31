#!/usr/bin/env python3
import json
import urllib.error
import urllib.request


BASE_URLS = {
    "api_gateway": "http://localhost:8000",
    "customer": "http://localhost:8001",
    "staff": "http://localhost:8002",
    "laptop": "http://localhost:8003",
    "mobile": "http://localhost:8004",
    "cart": "http://localhost:8005",
    "order": "http://localhost:8006",
    "auth": "http://localhost:8007",
}


def request_json(method, url, payload=None):
    data = None
    headers = {"Content-Type": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = resp.read().decode("utf-8")
            return resp.getcode(), json.loads(body) if body else {}
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8")
        try:
            parsed = json.loads(body) if body else {}
        except json.JSONDecodeError:
            parsed = {"error": body}
        return e.code, parsed


def find_by_email(items, email):
    for item in items:
        if item.get("email") == email:
            return item
    return None


def ensure_customer(name, email, password, phone="", address=""):
    list_url = f"{BASE_URLS['customer']}/customers/"
    code, data = request_json("GET", list_url)
    if code != 200:
        raise RuntimeError(f"Cannot list customers: {code} {data}")

    existing = find_by_email(data, email)
    if existing:
        customer_id = existing["id"]
        request_json("PATCH", f"{BASE_URLS['customer']}/customers/{customer_id}/", {
            "name": name,
            "phone": phone,
            "address": address,
            "password": password,
        })
        return customer_id

    code, data = request_json("POST", list_url, {
        "name": name,
        "email": email,
        "password": password,
        "phone": phone,
        "address": address,
    })
    if code not in (200, 201):
        raise RuntimeError(f"Cannot create customer {email}: {code} {data}")
    return data["id"]


def ensure_staff(name, email, password, role="sales", phone=""):
    list_url = f"{BASE_URLS['staff']}/staff/"
    code, data = request_json("GET", list_url)
    if code != 200:
        raise RuntimeError(f"Cannot list staff: {code} {data}")

    existing = find_by_email(data, email)
    if existing:
        staff_id = existing["id"]
        request_json("PATCH", f"{BASE_URLS['staff']}/staff/{staff_id}/", {
            "name": name,
            "role": role,
            "phone": phone,
            "password": password,
            "is_active": True,
        })
        return staff_id

    code, data = request_json("POST", list_url, {
        "name": name,
        "email": email,
        "password": password,
        "role": role,
        "phone": phone,
    })
    if code not in (200, 201):
        raise RuntimeError(f"Cannot create staff {email}: {code} {data}")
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


def ensure_service_health():
    checks = [
        ("api_gateway", "/health/"),
        ("customer", "/customers/"),
        ("staff", "/staff/"),
        ("laptop", "/laptops/"),
        ("mobile", "/mobiles/"),
        ("cart", "/carts/999999/"),
        ("order", "/orders/"),
        ("auth", "/auth/validate/"),
    ]
    for service, path in checks:
        method = "GET"
        payload = None
        if service == "auth":
            method = "POST"
            payload = {"token": "invalid"}
        code, _ = request_json(method, f"{BASE_URLS[service]}{path}", payload)
        if code >= 500:
            raise RuntimeError(f"Service not ready: {service} returned {code}")


def get_products():
    l_code, laptops = request_json("GET", f"{BASE_URLS['laptop']}/laptops/")
    m_code, mobiles = request_json("GET", f"{BASE_URLS['mobile']}/mobiles/")
    if l_code != 200 or m_code != 200:
        raise RuntimeError("Cannot fetch products from laptop/mobile services")
    if not laptops or not mobiles:
        raise RuntimeError("No products found. Ensure fixtures are loaded in laptop/mobile services.")
    return laptops, mobiles


def clear_cart(customer_id):
    request_json("DELETE", f"{BASE_URLS['cart']}/carts/{customer_id}/clear/")


def add_cart_item(customer_id, product_id, product_type, quantity):
    code, data = request_json("POST", f"{BASE_URLS['cart']}/cart-items/", {
        "customer_id": customer_id,
        "product_id": product_id,
        "product_type": product_type,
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
        raise RuntimeError(f"Cannot update order status #{order_id} -> {status_value}: {code} {data}")


def ensure_orders_for_customer(customer_id, laptops, mobiles):
    code, existing = request_json("GET", f"{BASE_URLS['order']}/orders/customer/{customer_id}/")
    if code != 200:
        raise RuntimeError(f"Cannot fetch existing orders: {code} {existing}")
    if len(existing) >= 4:
        return existing

    created = []
    scenarios = [
        {
            "payment_method": "cod",
            "note": "Test flow: pending order",
            "status": "pending",
            "items": [
                {"product_id": laptops[0]["id"], "product_type": "laptop", "quantity": 1},
                {"product_id": mobiles[0]["id"], "product_type": "mobile", "quantity": 1},
            ],
        },
        {
            "payment_method": "bank_transfer",
            "note": "Test flow: confirmed order",
            "status": "confirmed",
            "items": [
                {"product_id": laptops[1]["id"], "product_type": "laptop", "quantity": 1},
            ],
        },
        {
            "payment_method": "e_wallet",
            "note": "Test flow: shipping order",
            "status": "shipping",
            "items": [
                {"product_id": mobiles[1]["id"], "product_type": "mobile", "quantity": 2},
            ],
        },
        {
            "payment_method": "cod",
            "note": "Test flow: delivered order",
            "status": "delivered",
            "items": [
                {"product_id": laptops[2]["id"], "product_type": "laptop", "quantity": 1},
            ],
        },
    ]

    for s in scenarios:
        order = create_order(
            customer_id=customer_id,
            shipping_address="123 Test Street, Ho Chi Minh City",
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
    laptops, mobiles = get_products()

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
        cid = ensure_customer(c["name"], c["email"], c["password"], c["phone"], c["address"])
        ensure_auth_user(c["email"], c["password"], "customer")
        customer_ids.append(cid)

    for s in staffs:
        ensure_staff(s["name"], s["email"], s["password"], s["role"], s["phone"])
        ensure_auth_user(s["email"], s["password"], "staff")

    # Seed cart for Customer 02 (for cart/checkout UI testing)
    cart_customer = customer_ids[1]
    clear_cart(cart_customer)
    add_cart_item(cart_customer, laptops[3]["id"], "laptop", 1)
    add_cart_item(cart_customer, mobiles[3]["id"], "mobile", 1)

    # Seed orders for Customer 01 (for order history/status testing)
    order_customer = customer_ids[0]
    ensure_orders_for_customer(order_customer, laptops, mobiles)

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
