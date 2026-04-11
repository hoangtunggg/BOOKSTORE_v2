from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CategoryMetadataViewSet, BrandViewSet, AttributeDefinitionViewSet

router = DefaultRouter()
router.register(r'categories', CategoryMetadataViewSet, basename='catalog-category')
router.register(r'brands', BrandViewSet, basename='catalog-brand')
router.register(r'attributes', AttributeDefinitionViewSet, basename='catalog-attribute')

urlpatterns = [path('', include(router.urls))]
