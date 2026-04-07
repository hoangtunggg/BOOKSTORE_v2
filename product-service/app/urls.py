from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    CategoryViewSet, ProductViewSet, ProductImageViewSet,
    ProductVariantViewSet, ProductAttributeViewSet, BrandViewSet,
    ReviewViewSet, WishlistView
)

router = DefaultRouter()
router.register(r'categories', CategoryViewSet, basename='category')
router.register(r'products', ProductViewSet, basename='product')
router.register(r'product-images', ProductImageViewSet, basename='product-image')
router.register(r'product-variants', ProductVariantViewSet, basename='product-variant')
router.register(r'product-attributes', ProductAttributeViewSet, basename='product-attribute')
router.register(r'brands', BrandViewSet, basename='brand')
router.register(r'reviews', ReviewViewSet, basename='review')

urlpatterns = [
    path('', include(router.urls)),
    # Wishlist endpoints
    path('wishlist/<int:customer_id>/', WishlistView.as_view(), name='wishlist-list'),
    path('wishlist/', WishlistView.as_view(), name='wishlist-add'),
    path('wishlist/<int:customer_id>/<int:product_id>/', WishlistView.as_view(), name='wishlist-remove'),
]
