import requests
from decimal import Decimal
from django.conf import settings
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.hashers import make_password


# ==================== HELPER FUNCTIONS ====================

def get_customer_from_session(request):
    """Get customer info from session"""
    customer_id = request.session.get('customer_id')
    if customer_id:
        return {
            'id': customer_id,
            'name': request.session.get('customer_name', ''),
            'email': request.session.get('customer_email', '')
        }
    return None


def get_staff_from_session(request):
    """Get staff info from session"""
    staff_id = request.session.get('staff_id')
    if staff_id:
        return {
            'id': staff_id,
            'name': request.session.get('staff_name', ''),
            'email': request.session.get('staff_email', ''),
            'role': request.session.get('staff_role', '')
        }
    return None


def get_cart_count(customer_id):
    """Get number of items in cart"""
    try:
        response = requests.get(f"{settings.CART_SERVICE_URL}/carts/{customer_id}/", timeout=2)
        if response.status_code == 200:
            cart = response.json()
            return sum(item['quantity'] for item in cart.get('items', []))
    except Exception:
        pass
    return 0


def fetch_products(params=None):
    """Fetch products from product-service"""
    try:
        response = requests.get(f"{settings.PRODUCT_SERVICE_URL}/products/", params=params, timeout=3)
        if response.status_code == 200:
            data = response.json()
            # Handle pagination response
            if isinstance(data, dict) and 'results' in data:
                return data['results']
            return data
    except Exception:
        pass
    return []


def fetch_categories():
    """Fetch categories tree from product-service"""
    try:
        response = requests.get(f"{settings.PRODUCT_SERVICE_URL}/categories/tree/", timeout=3)
        if response.status_code == 200:
            return response.json()
    except Exception:
        pass
    return []


def fetch_brands():
    """Fetch brands from product-service"""
    try:
        response = requests.get(f"{settings.PRODUCT_SERVICE_URL}/brands/", timeout=3)
        if response.status_code == 200:
            return response.json()
    except Exception:
        pass
    return []


def fetch_product_detail(product_id):
    """Fetch single product detail"""
    try:
        response = requests.get(f"{settings.PRODUCT_SERVICE_URL}/products/{product_id}/", timeout=3)
        if response.status_code == 200:
            return response.json()
    except Exception:
        pass
    return None


# ==================== STORE VIEWS ====================

def store_home(request):
    """Store homepage with all products"""
    customer = get_customer_from_session(request)
    cart_count = get_cart_count(customer['id']) if customer else 0

    # Fetch products and categories
    products = fetch_products({'status': 'active', 'is_featured': 'true'})
    categories = fetch_categories()
    
    # Search filter
    q = request.GET.get('q', '')
    if q:
        products = fetch_products({'q': q, 'status': 'active'})

    context = {
        'customer': customer,
        'cart_count': cart_count,
        'products': products[:12],
        'categories': categories,
        'q': q,
    }
    return render(request, 'store_home.html', context)


def store_products(request):
    """Product listing page with filters"""
    customer = get_customer_from_session(request)
    cart_count = get_cart_count(customer['id']) if customer else 0

    params = {'status': 'active'}
    q = request.GET.get('q', '')
    category = request.GET.get('category', '')
    brand = request.GET.get('brand', '')
    min_price = request.GET.get('min_price', '')
    max_price = request.GET.get('max_price', '')
    sort = request.GET.get('sort', '')

    if q:
        params['q'] = q
    if category:
        params['category'] = category
    if min_price:
        params['min_price'] = min_price
    if max_price:
        params['max_price'] = max_price

    products = fetch_products(params)
    categories = fetch_categories()
    brands = fetch_brands()

    context = {
        'customer': customer,
        'cart_count': cart_count,
        'products': products,
        'categories': categories,
        'brands': brands,
        'q': q,
        'selected_category': category,
        'selected_brand': brand,
        'min_price': min_price,
        'max_price': max_price,
        'sort': sort,
    }
    return render(request, 'store_products.html', context)


def store_product_detail(request, product_id):
    """Product detail page"""
    customer = get_customer_from_session(request)
    cart_count = get_cart_count(customer['id']) if customer else 0

    product = fetch_product_detail(product_id)
    if not product:
        messages.error(request, 'Sản phẩm không tồn tại')
        return redirect('store_home')

    # Fetch related products
    related = fetch_products({
        'category': product.get('category'),
        'status': 'active'
    })[:4]

    context = {
        'customer': customer,
        'cart_count': cart_count,
        'product': product,
        'related_products': [p for p in related if p['id'] != product_id],
    }
    return render(request, 'store_product_detail.html', context)


def store_laptops(request):
    """Laptop listing page - redirect to products with category filter"""
    return redirect('/store/products/?category=3')  # category 3 = Laptop


def store_mobiles(request):
    """Mobile listing page - redirect to products with category filter"""
    return redirect('/store/products/?category=2')  # category 2 = Điện thoại
    if q:
        params['q'] = q
    if brand:
        params['brand'] = brand

    laptops = fetch_laptops(params)

    # Get unique brands for filter
    all_laptops = fetch_laptops()
    brands = sorted(set(l['brand'] for l in all_laptops))

    context = {
        'customer': customer,
        'cart_count': cart_count,
        'laptops': laptops,
        'brands': brands,
        'q': q,
        'selected_brand': brand,
    }
    return render(request, 'store_laptops.html', context)


def store_laptop_detail(request, pk):
    """Laptop detail page"""
    customer = get_customer_from_session(request)
    cart_count = get_cart_count(customer['id']) if customer else 0

    try:
        response = requests.get(f"{settings.LAPTOP_SERVICE_URL}/laptops/{pk}/", timeout=3)
        if response.status_code == 200:
            laptop = response.json()
        else:
            messages.error(request, 'Laptop not found')
            return redirect('store_laptops')
    except Exception:
        messages.error(request, 'Cannot connect to server')
        return redirect('store_laptops')

    context = {
        'customer': customer,
        'cart_count': cart_count,
        'product': laptop,
        'product_type': 'laptop',
    }
    return render(request, 'store_product_detail.html', context)


def store_mobiles(request):
    """Mobile listing page"""
    customer = get_customer_from_session(request)
    cart_count = get_cart_count(customer['id']) if customer else 0

    params = {}
    q = request.GET.get('q', '')
    brand = request.GET.get('brand', '')
    if q:
        params['q'] = q
    if brand:
        params['brand'] = brand

    mobiles = fetch_mobiles(params)

    # Get unique brands for filter
    all_mobiles = fetch_mobiles()
    brands = sorted(set(m['brand'] for m in all_mobiles))

    context = {
        'customer': customer,
        'cart_count': cart_count,
        'mobiles': mobiles,
        'brands': brands,
        'q': q,
        'selected_brand': brand,
    }
    return render(request, 'store_mobiles.html', context)


def store_mobile_detail(request, pk):
    """Mobile detail page"""
    customer = get_customer_from_session(request)
    cart_count = get_cart_count(customer['id']) if customer else 0

    try:
        response = requests.get(f"{settings.MOBILE_SERVICE_URL}/mobiles/{pk}/", timeout=3)
        if response.status_code == 200:
            mobile = response.json()
        else:
            messages.error(request, 'Mobile not found')
            return redirect('store_mobiles')
    except Exception:
        messages.error(request, 'Cannot connect to server')
        return redirect('store_mobiles')

    context = {
        'customer': customer,
        'cart_count': cart_count,
        'product': mobile,
        'product_type': 'mobile',
    }
    return render(request, 'store_product_detail.html', context)


def store_login(request):
    """Customer login page"""
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')

        try:
            # Login with customer-service
            response = requests.post(
                f"{settings.CUSTOMER_SERVICE_URL}/customers/login/",
                json={'email': email, 'password': password},
                timeout=3
            )

            if response.status_code == 200:
                data = response.json()
                customer = data.get('customer', {})

                # Store in session
                request.session['customer_id'] = customer.get('id')
                request.session['customer_name'] = customer.get('name')
                request.session['customer_email'] = customer.get('email')

                # Get JWT token from auth-service
                try:
                    auth_response = requests.post(
                        f"{settings.AUTH_SERVICE_URL}/auth/login/",
                        json={'email': email, 'password': password},
                        timeout=2
                    )
                    if auth_response.status_code == 200:
                        token = auth_response.json().get('token')
                        request.session['jwt_token'] = token
                except Exception:
                    pass

                messages.success(request, f'Welcome {customer.get("name")}!')
                return redirect('store_home')
            else:
                messages.error(request, 'Invalid email or password')
        except Exception:
            messages.error(request, 'Cannot connect to server')

    return render(request, 'store_login.html')


def store_register(request):
    """Customer registration page"""
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        password = request.POST.get('password')
        phone = request.POST.get('phone', '')

        try:
            # Register with customer-service
            response = requests.post(
                f"{settings.CUSTOMER_SERVICE_URL}/customers/",
                json={'name': name, 'email': email, 'password': password, 'phone': phone},
                timeout=3
            )

            if response.status_code == 201:
                # Also register with auth-service
                try:
                    requests.post(
                        f"{settings.AUTH_SERVICE_URL}/auth/register/",
                        json={'email': email, 'password': password, 'role': 'customer'},
                        timeout=2
                    )
                except Exception:
                    pass

                messages.success(request, 'Registration successful! Please sign in.')
                return redirect('store_login')
            else:
                error = response.json().get('error', 'Registration failed')
                messages.error(request, error)
        except Exception:
            messages.error(request, 'Cannot connect to server')

    return render(request, 'store_register.html')


def store_logout(request):
    """Customer logout"""
    request.session.flush()
    messages.success(request, 'Successfully logged out')
    return redirect('store_home')


def store_profile(request):
    """Customer profile page"""
    customer = get_customer_from_session(request)
    if not customer:
        return redirect('store_login')

    cart_count = get_cart_count(customer['id'])

    # Get full customer info
    try:
        response = requests.get(f"{settings.CUSTOMER_SERVICE_URL}/customers/{customer['id']}/", timeout=3)
        if response.status_code == 200:
            customer = response.json()
    except Exception:
        pass

    if request.method == 'POST':
        name = request.POST.get('name')
        phone = request.POST.get('phone')
        address = request.POST.get('address')

        try:
            response = requests.patch(
                f"{settings.CUSTOMER_SERVICE_URL}/customers/{customer['id']}/",
                json={'name': name, 'phone': phone, 'address': address},
                timeout=3
            )
            if response.status_code == 200:
                request.session['customer_name'] = name
                messages.success(request, 'Updated successfully')
                return redirect('store_profile')
        except Exception:
            messages.error(request, 'Cannot update')

    context = {
        'customer': customer,
        'cart_count': cart_count,
    }
    return render(request, 'store_profile.html', context)


def store_cart(request):
    """Shopping cart page"""
    customer = get_customer_from_session(request)
    if not customer:
        return redirect('store_login')

    cart_items = []
    total = Decimal('0')

    try:
        response = requests.get(f"{settings.CART_SERVICE_URL}/carts/{customer['id']}/", timeout=3)
        if response.status_code == 200:
            cart = response.json()
            for item in cart.get('items', []):
                # Fetch product details
                product_type = item['product_type']
                product_id = item['product_id']

                if product_type == 'laptop':
                    prod_response = requests.get(f"{settings.LAPTOP_SERVICE_URL}/laptops/{product_id}/", timeout=2)
                else:
                    prod_response = requests.get(f"{settings.MOBILE_SERVICE_URL}/mobiles/{product_id}/", timeout=2)

                if prod_response.status_code == 200:
                    product = prod_response.json()
                    item['product'] = product
                    item['subtotal'] = Decimal(str(product['price'])) * item['quantity']
                    total += item['subtotal']
                    cart_items.append(item)
    except Exception:
        pass

    context = {
        'customer': customer,
        'cart_count': len(cart_items),
        'cart_items': cart_items,
        'total': total,
        'shipping_fee': Decimal('30000'),
        'grand_total': total + Decimal('30000'),
    }
    return render(request, 'store_cart.html', context)


def store_add_to_cart(request):
    """Add item to cart"""
    customer = get_customer_from_session(request)
    if not customer:
        return redirect('store_login')

    if request.method == 'POST':
        product_id = request.POST.get('product_id')
        product_type = request.POST.get('product_type')
        quantity = int(request.POST.get('quantity', 1))

        try:
            response = requests.post(
                f"{settings.CART_SERVICE_URL}/cart-items/",
                json={
                    'customer_id': customer['id'],
                    'product_id': int(product_id),
                    'product_type': product_type,
                    'quantity': quantity
                },
                timeout=3
            )

            if response.status_code == 201:
                messages.success(request, 'Added to cart')
            else:
                error = response.json().get('error', 'Cannot add to cart')
                messages.error(request, error)
        except Exception:
            messages.error(request, 'Cannot connect to server')

    next_url = request.POST.get('next', 'store_home')
    return redirect(next_url)


def store_remove_from_cart(request, product_type, product_id):
    """Remove item from cart"""
    customer = get_customer_from_session(request)
    if not customer:
        return redirect('store_login')

    try:
        # Get cart first to get cart_id
        cart_response = requests.get(f"{settings.CART_SERVICE_URL}/carts/{customer['id']}/", timeout=2)
        if cart_response.status_code == 200:
            cart = cart_response.json()
            cart_id = cart['id']

            response = requests.delete(
                f"{settings.CART_SERVICE_URL}/cart-items/{cart_id}/{product_type}/{product_id}/",
                timeout=3
            )

            if response.status_code == 204:
                messages.success(request, 'Removed from cart')
    except Exception:
        messages.error(request, 'Cannot remove')

    return redirect('store_cart')


def store_checkout(request):
    """Checkout page"""
    customer = get_customer_from_session(request)
    if not customer:
        return redirect('store_login')

    if request.method == 'POST':
        shipping_address = request.POST.get('shipping_address')
        payment_method = request.POST.get('payment_method', 'cod')
        note = request.POST.get('note', '')

        # Get cart items
        try:
            cart_response = requests.get(f"{settings.CART_SERVICE_URL}/carts/{customer['id']}/", timeout=3)
            if cart_response.status_code != 200:
                messages.error(request, 'Cart is empty')
                return redirect('store_cart')

            cart = cart_response.json()
            items = cart.get('items', [])
            if not items:
                messages.error(request, 'Cart is empty')
                return redirect('store_cart')

            # Create order
            order_items = []
            for item in items:
                order_items.append({
                    'product_id': item['product_id'],
                    'product_type': item['product_type'],
                    'quantity': item['quantity']
                })

            order_response = requests.post(
                f"{settings.ORDER_SERVICE_URL}/orders/",
                json={
                    'customer_id': customer['id'],
                    'shipping_address': shipping_address,
                    'payment_method': payment_method,
                    'note': note,
                    'items': order_items
                },
                timeout=5
            )

            if order_response.status_code == 201:
                # Clear cart
                requests.delete(f"{settings.CART_SERVICE_URL}/carts/{customer['id']}/clear/", timeout=2)

                order = order_response.json()
                messages.success(request, f'Order placed successfully! Order ID: #{order["id"]}')
                return redirect('store_order_detail', order_id=order['id'])
            else:
                error = order_response.json().get('error', 'Order placement failed')
                messages.error(request, error)
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

    return redirect('store_cart')


def store_orders(request):
    """Customer order history"""
    customer = get_customer_from_session(request)
    if not customer:
        return redirect('store_login')

    cart_count = get_cart_count(customer['id'])
    orders = []

    try:
        response = requests.get(f"{settings.ORDER_SERVICE_URL}/orders/customer/{customer['id']}/", timeout=3)
        if response.status_code == 200:
            orders = response.json()
    except Exception:
        pass

    context = {
        'customer': customer,
        'cart_count': cart_count,
        'orders': orders,
    }
    return render(request, 'store_orders.html', context)


def store_order_detail(request, order_id):
    """Order detail page"""
    customer = get_customer_from_session(request)
    if not customer:
        return redirect('store_login')

    cart_count = get_cart_count(customer['id'])

    try:
        response = requests.get(f"{settings.ORDER_SERVICE_URL}/orders/{order_id}/", timeout=3)
        if response.status_code == 200:
            order = response.json()
            # Verify order belongs to customer
            if order['customer_id'] != customer['id']:
                messages.error(request, 'Order not found')
                return redirect('store_orders')
        else:
            messages.error(request, 'Order not found')
            return redirect('store_orders')
    except Exception:
        messages.error(request, 'Cannot load order information')
        return redirect('store_orders')

    context = {
        'customer': customer,
        'cart_count': cart_count,
        'order': order,
    }
    return render(request, 'store_order_detail.html', context)


def store_cancel_order(request, order_id):
    """Cancel an order"""
    customer = get_customer_from_session(request)
    if not customer:
        return redirect('store_login')

    try:
        response = requests.delete(f"{settings.ORDER_SERVICE_URL}/orders/{order_id}/", timeout=3)
        if response.status_code == 200:
            messages.success(request, 'Order cancelled successfully')
        else:
            error = response.json().get('error', 'Cannot cancel order')
            messages.error(request, error)
    except Exception:
        messages.error(request, 'Cannot connect to server')

    return redirect('store_order_detail', order_id=order_id)


# ==================== STAFF VIEWS ====================

def staff_login(request):
    """Staff login page"""
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')

        try:
            response = requests.post(
                f"{settings.STAFF_SERVICE_URL}/staff/login/",
                json={'email': email, 'password': password},
                timeout=3
            )

            if response.status_code == 200:
                data = response.json()
                staff = data.get('staff', {})

                # Store in session
                request.session['staff_id'] = staff.get('id')
                request.session['staff_name'] = staff.get('name')
                request.session['staff_email'] = staff.get('email')
                request.session['staff_role'] = staff.get('role')

                # Get JWT token
                try:
                    auth_response = requests.post(
                        f"{settings.AUTH_SERVICE_URL}/auth/login/",
                        json={'email': email, 'password': password},
                        timeout=2
                    )
                    if auth_response.status_code == 200:
                        token = auth_response.json().get('token')
                        request.session['jwt_token'] = token
                except Exception:
                    pass

                messages.success(request, f'Welcome {staff.get("name")}!')
                return redirect('staff_dashboard')
            else:
                messages.error(request, 'Invalid email or password')
        except Exception:
            messages.error(request, 'Cannot connect to server')

    return render(request, 'staff_login.html')


def staff_logout(request):
    """Staff logout"""
    request.session.flush()
    messages.success(request, 'Successfully logged out')
    return redirect('staff_login')


def staff_dashboard(request):
    """Staff dashboard"""
    staff = get_staff_from_session(request)
    if not staff:
        return redirect('staff_login')

    laptops = fetch_laptops()
    mobiles = fetch_mobiles()

    context = {
        'staff': staff,
        'laptop_count': len(laptops),
        'mobile_count': len(mobiles),
        'total_products': len(laptops) + len(mobiles),
    }
    return render(request, 'staff_dashboard.html', context)


def staff_laptops(request):
    """Staff laptop management"""
    staff = get_staff_from_session(request)
    if not staff:
        return redirect('staff_login')

    laptops = fetch_laptops()

    context = {
        'staff': staff,
        'laptops': laptops,
    }
    return render(request, 'staff_laptops.html', context)


def staff_laptop_add(request):
    """Add new laptop"""
    staff = get_staff_from_session(request)
    if not staff:
        return redirect('staff_login')

    if request.method == 'POST':
        data = {
            'name': request.POST.get('name'),
            'brand': request.POST.get('brand'),
            'processor': request.POST.get('processor'),
            'ram': request.POST.get('ram'),
            'storage': request.POST.get('storage'),
            'screen_size': request.POST.get('screen_size'),
            'graphics': request.POST.get('graphics', ''),
            'price': request.POST.get('price'),
            'stock': request.POST.get('stock'),
            'description': request.POST.get('description', ''),
            'image_url': request.POST.get('image_url', ''),
        }

        try:
            response = requests.post(f"{settings.LAPTOP_SERVICE_URL}/laptops/", json=data, timeout=3)
            if response.status_code == 201:
                messages.success(request, 'Laptop added successfully')
                return redirect('staff_laptops')
            else:
                messages.error(request, 'Failed to add')
        except Exception:
            messages.error(request, 'Cannot connect to server')

    context = {'staff': staff, 'action': 'add'}
    return render(request, 'staff_laptop_form.html', context)


def staff_laptop_edit(request, pk):
    """Edit laptop"""
    staff = get_staff_from_session(request)
    if not staff:
        return redirect('staff_login')

    try:
        response = requests.get(f"{settings.LAPTOP_SERVICE_URL}/laptops/{pk}/", timeout=3)
        if response.status_code != 200:
            messages.error(request, 'Laptop not found')
            return redirect('staff_laptops')
        laptop = response.json()
    except Exception:
        messages.error(request, 'Cannot load data')
        return redirect('staff_laptops')

    if request.method == 'POST':
        data = {
            'name': request.POST.get('name'),
            'brand': request.POST.get('brand'),
            'processor': request.POST.get('processor'),
            'ram': request.POST.get('ram'),
            'storage': request.POST.get('storage'),
            'screen_size': request.POST.get('screen_size'),
            'graphics': request.POST.get('graphics', ''),
            'price': request.POST.get('price'),
            'stock': request.POST.get('stock'),
            'description': request.POST.get('description', ''),
            'image_url': request.POST.get('image_url', ''),
        }

        try:
            response = requests.patch(f"{settings.LAPTOP_SERVICE_URL}/laptops/{pk}/", json=data, timeout=3)
            if response.status_code == 200:
                messages.success(request, 'Updated successfully')
                return redirect('staff_laptops')
            else:
                messages.error(request, 'Update failed')
        except Exception:
            messages.error(request, 'Cannot connect to server')

    context = {'staff': staff, 'laptop': laptop, 'action': 'edit'}
    return render(request, 'staff_laptop_form.html', context)


def staff_mobiles(request):
    """Staff mobile management"""
    staff = get_staff_from_session(request)
    if not staff:
        return redirect('staff_login')

    mobiles = fetch_mobiles()

    context = {
        'staff': staff,
        'mobiles': mobiles,
    }
    return render(request, 'staff_mobiles.html', context)


def staff_mobile_add(request):
    """Add new mobile"""
    staff = get_staff_from_session(request)
    if not staff:
        return redirect('staff_login')

    if request.method == 'POST':
        data = {
            'name': request.POST.get('name'),
            'brand': request.POST.get('brand'),
            'processor': request.POST.get('processor'),
            'ram': request.POST.get('ram'),
            'storage': request.POST.get('storage'),
            'screen_size': request.POST.get('screen_size'),
            'camera': request.POST.get('camera'),
            'battery': request.POST.get('battery'),
            'price': request.POST.get('price'),
            'stock': request.POST.get('stock'),
            'description': request.POST.get('description', ''),
            'image_url': request.POST.get('image_url', ''),
        }

        try:
            response = requests.post(f"{settings.MOBILE_SERVICE_URL}/mobiles/", json=data, timeout=3)
            if response.status_code == 201:
                messages.success(request, 'Mobile added successfully')
                return redirect('staff_mobiles')
            else:
                messages.error(request, 'Failed to add')
        except Exception:
            messages.error(request, 'Cannot connect to server')

    context = {'staff': staff, 'action': 'add'}
    return render(request, 'staff_mobile_form.html', context)


def staff_mobile_edit(request, pk):
    """Edit mobile"""
    staff = get_staff_from_session(request)
    if not staff:
        return redirect('staff_login')

    try:
        response = requests.get(f"{settings.MOBILE_SERVICE_URL}/mobiles/{pk}/", timeout=3)
        if response.status_code != 200:
            messages.error(request, 'Mobile not found')
            return redirect('staff_mobiles')
        mobile = response.json()
    except Exception:
        messages.error(request, 'Cannot load data')
        return redirect('staff_mobiles')

    if request.method == 'POST':
        data = {
            'name': request.POST.get('name'),
            'brand': request.POST.get('brand'),
            'processor': request.POST.get('processor'),
            'ram': request.POST.get('ram'),
            'storage': request.POST.get('storage'),
            'screen_size': request.POST.get('screen_size'),
            'camera': request.POST.get('camera'),
            'battery': request.POST.get('battery'),
            'price': request.POST.get('price'),
            'stock': request.POST.get('stock'),
            'description': request.POST.get('description', ''),
            'image_url': request.POST.get('image_url', ''),
        }

        try:
            response = requests.patch(f"{settings.MOBILE_SERVICE_URL}/mobiles/{pk}/", json=data, timeout=3)
            if response.status_code == 200:
                messages.success(request, 'Updated successfully')
                return redirect('staff_mobiles')
            else:
                messages.error(request, 'Update failed')
        except Exception:
            messages.error(request, 'Cannot connect to server')

    context = {'staff': staff, 'mobile': mobile, 'action': 'edit'}
    return render(request, 'staff_mobile_form.html', context)


def staff_orders(request):
    """Staff order management"""
    staff = get_staff_from_session(request)
    if not staff:
        return redirect('staff_login')

    orders = []
    try:
        response = requests.get(f"{settings.ORDER_SERVICE_URL}/orders/", timeout=3)
        if response.status_code == 200:
            orders = response.json()
    except Exception:
        pass

    context = {
        'staff': staff,
        'orders': orders,
    }
    return render(request, 'staff_orders.html', context)


def staff_order_update(request, order_id):
    """Update order status"""
    staff = get_staff_from_session(request)
    if not staff:
        return redirect('staff_login')

    if request.method == 'POST':
        new_status = request.POST.get('status')
        try:
            response = requests.patch(
                f"{settings.ORDER_SERVICE_URL}/orders/{order_id}/",
                json={'status': new_status},
                timeout=3
            )
            if response.status_code == 200:
                messages.success(request, 'Status updated successfully')
            else:
                messages.error(request, 'Update failed')
        except Exception:
            messages.error(request, 'Cannot connect to server')

    return redirect('staff_orders')


# ==================== OTHER VIEWS ====================

def home(request):
    """Redirect to store home"""
    return redirect('store_home')


def health(request):
    """Health check endpoint"""
    from django.http import JsonResponse
    return JsonResponse({'status': 'healthy'})


# ==================== AI CONSULTATION ====================

def store_ai_chat(request):
    """AI Chat consultation"""
    customer = get_customer_from_session(request)
    
    if request.method == 'POST':
        message = request.POST.get('message', '')
        session_id = request.session.get('ai_session_id', '')
        
        customer_id = customer.get('id', 0) if customer else 0
        
        try:
            payload = {
                'customer_id': customer_id,
                'message': message,
            }
            if session_id:
                payload['session_id'] = session_id
            
            response = requests.post(
                f"{settings.AI_SERVICE_URL}/api/ai/chat/",
                json=payload,
                timeout=30
            )
            if response.status_code == 200:
                data = response.json()
                request.session['ai_session_id'] = data.get('session_id', '')
                
                from django.http import JsonResponse
                return JsonResponse({
                    'success': True,
                    'message': data.get('message', ''),
                    'sources': data.get('sources', []),
                    'suggested_products': data.get('suggested_products', [])
                })
            else:
                from django.http import JsonResponse
                return JsonResponse({'success': False, 'error': 'AI service error'}, status=500)
        except Exception as e:
            from django.http import JsonResponse
            return JsonResponse({'success': False, 'error': str(e)}, status=500)
    
    # GET request - render chat page
    context = {
        'customer': customer,
    }
    return render(request, 'store_ai_chat.html', context)


def store_ai_recommend(request):
    """Get AI product recommendations"""
    customer = get_customer_from_session(request)
    customer_id = customer.get('id', 0) if customer else 0
    
    category = request.GET.get('category')
    budget = request.GET.get('budget')
    limit = request.GET.get('limit', 5)
    
    try:
        payload = {
            'customer_id': customer_id,
            'limit': int(limit)
        }
        if category:
            payload['category'] = int(category)
        if budget:
            payload['budget'] = float(budget)
        
        response = requests.post(
            f"{settings.AI_SERVICE_URL}/api/ai/recommend/",
            json=payload,
            timeout=10
        )
        if response.status_code == 200:
            from django.http import JsonResponse
            return JsonResponse(response.json())
        else:
            from django.http import JsonResponse
            return JsonResponse({'error': 'AI service error'}, status=500)
    except Exception as e:
        from django.http import JsonResponse
        return JsonResponse({'error': str(e)}, status=500)
