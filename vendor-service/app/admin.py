from django.contrib import admin
from .models import Vendor, VendorFollower, VendorBankAccount

@admin.register(Vendor)
class VendorAdmin(admin.ModelAdmin):
    list_display = ['id', 'shop_name', 'user_id', 'status', 'is_verified', 'rating_avg', 'created_at']
    list_filter = ['status', 'is_verified', 'city']
    search_fields = ['shop_name', 'slug', 'email']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(VendorFollower)
class VendorFollowerAdmin(admin.ModelAdmin):
    list_display = ['id', 'vendor', 'customer_id', 'followed_at']
    list_filter = ['followed_at']


@admin.register(VendorBankAccount)
class VendorBankAccountAdmin(admin.ModelAdmin):
    list_display = ['id', 'vendor', 'bank_name', 'account_number', 'is_primary', 'created_at']
    list_filter = ['is_primary', 'bank_name']
