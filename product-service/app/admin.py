from django.contrib import admin
from .models import Category, Product, ProductImage, ProductVariant, ProductAttribute, Brand, Review, Wishlist


class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'parent', 'level', 'is_active', 'sort_order')
    list_filter = ('is_active', 'level')
    search_fields = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    ordering = ('sort_order', 'name')


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 1


class ProductAttributeInline(admin.TabularInline):
    model = ProductAttribute
    extra = 1


class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'brand', 'vendor_id', 'base_price', 'sale_price', 'stock', 'status', 'is_featured')
    list_filter = ('status', 'is_featured', 'category', 'brand')
    search_fields = ('name', 'slug', 'sku')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [ProductImageInline, ProductVariantInline, ProductAttributeInline]
    ordering = ('-created_at',)


class ProductImageAdmin(admin.ModelAdmin):
    list_display = ('product', 'is_primary', 'sort_order')
    list_filter = ('is_primary',)


class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ('name', 'product', 'sku', 'price', 'stock', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name', 'sku')


class ProductAttributeAdmin(admin.ModelAdmin):
    list_display = ('product', 'attribute_name', 'attribute_value', 'sort_order')
    search_fields = ('attribute_name', 'attribute_value')


class BrandAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'is_active', 'sort_order')
    list_filter = ('is_active',)
    search_fields = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    ordering = ('sort_order', 'name')


class ReviewAdmin(admin.ModelAdmin):
    list_display = ('product', 'customer_id', 'customer_name', 'rating', 'is_approved', 'created_at')
    list_filter = ('rating', 'is_approved', 'is_verified_purchase')
    search_fields = ('customer_name', 'comment')
    ordering = ('-created_at',)


class WishlistAdmin(admin.ModelAdmin):
    list_display = ('customer_id', 'product', 'created_at')
    search_fields = ('customer_id', 'product__name')
    ordering = ('-created_at',)


admin.site.register(Category, CategoryAdmin)
admin.site.register(Product, ProductAdmin)
admin.site.register(ProductImage, ProductImageAdmin)
admin.site.register(ProductVariant, ProductVariantAdmin)
admin.site.register(ProductAttribute, ProductAttributeAdmin)
admin.site.register(Brand, BrandAdmin)
admin.site.register(Review, ReviewAdmin)
admin.site.register(Wishlist, WishlistAdmin)
