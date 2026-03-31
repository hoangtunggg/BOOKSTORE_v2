from django.contrib import admin
from .models import Laptop

@admin.register(Laptop)
class LaptopAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'brand', 'processor', 'price', 'stock', 'created_at']
    list_filter = ['brand']
    search_fields = ['name', 'brand']
