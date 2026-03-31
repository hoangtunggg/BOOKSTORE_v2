from django.contrib import admin
from .models import Mobile

@admin.register(Mobile)
class MobileAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'brand', 'processor', 'price', 'stock', 'created_at']
    list_filter = ['brand']
    search_fields = ['name', 'brand']
