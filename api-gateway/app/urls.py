from django.urls import path
from . import views

urlpatterns = [
    # Home
    path('', views.home, name='home'),
    path('health/', views.health, name='health'),
    path('metrics/', views.metrics, name='metrics'),

    # ==================== STORE ROUTES ====================
    path('store/', views.store_home, name='store_home'),

    # Auth
    path('store/login/', views.store_login, name='store_login'),
    path('store/register/', views.store_register, name='store_register'),
    path('store/logout/', views.store_logout, name='store_logout'),
    path('store/profile/', views.store_profile, name='store_profile'),

    # Products
    path('store/laptops/', views.store_laptops, name='store_laptops'),
    path('store/laptop/<int:pk>/', views.store_laptop_detail, name='store_laptop_detail'),
    path('store/mobiles/', views.store_mobiles, name='store_mobiles'),
    path('store/mobile/<int:pk>/', views.store_mobile_detail, name='store_mobile_detail'),
    path('store/products/', views.store_products, name='store_products'),
    path('store/product/<int:product_id>/', views.store_product_detail, name='store_product_detail'),

    # Cart
    path('store/cart/', views.store_cart, name='store_cart'),
    path('store/add-to-cart/', views.store_add_to_cart, name='store_add_to_cart'),
    path('store/remove-from-cart/<int:product_id>/', views.store_remove_from_cart, name='store_remove_from_cart'),

    # Checkout & Orders
    path('store/checkout/', views.store_checkout, name='store_checkout'),
    path('store/orders/', views.store_orders, name='store_orders'),
    path('store/orders/<int:order_id>/', views.store_order_detail, name='store_order_detail'),
    path('store/orders/<int:order_id>/cancel/', views.store_cancel_order, name='store_cancel_order'),

    # AI Consultation
    path('store/ai/chat/', views.store_ai_chat, name='store_ai_chat'),
    path('store/ai/recommend/', views.store_ai_recommend, name='store_ai_recommend'),

    # ==================== STAFF ROUTES ====================
    path('staff/login/', views.staff_login, name='staff_login'),
    path('staff/logout/', views.staff_logout, name='staff_logout'),
    path('staff/', views.staff_dashboard, name='staff_dashboard'),

    # Laptop management
    path('staff/laptops/', views.staff_laptops, name='staff_laptops'),
    path('staff/laptops/add/', views.staff_laptop_add, name='staff_laptop_add'),
    path('staff/laptops/<int:pk>/edit/', views.staff_laptop_edit, name='staff_laptop_edit'),

    # Mobile management
    path('staff/mobiles/', views.staff_mobiles, name='staff_mobiles'),
    path('staff/mobiles/add/', views.staff_mobile_add, name='staff_mobile_add'),
    path('staff/mobiles/<int:pk>/edit/', views.staff_mobile_edit, name='staff_mobile_edit'),

    # Order management
    path('staff/orders/', views.staff_orders, name='staff_orders'),
    path('staff/orders/<int:order_id>/update/', views.staff_order_update, name='staff_order_update'),
]
