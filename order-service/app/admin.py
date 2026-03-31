from django.contrib import admin
from .models import Order, OrderItem

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'customer_id', 'status', 'payment_method', 'payment_status', 'grand_total', 'created_at']
    list_filter = ['status', 'payment_method', 'payment_status']
    search_fields = ['tracking_number', 'shipping_address']
    inlines = [OrderItemInline]

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['id', 'order', 'product_type', 'product_name', 'quantity', 'price']
    list_filter = ['product_type']
