from django.contrib import admin
from .models import AuthUser

@admin.register(AuthUser)
class AuthUserAdmin(admin.ModelAdmin):
    list_display = ['id', 'email', 'role', 'is_active', 'created_at']
    list_filter = ['role', 'is_active']
    search_fields = ['email']
