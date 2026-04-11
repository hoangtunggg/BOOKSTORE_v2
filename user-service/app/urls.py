from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ProductViewSet, UserRoleAssignmentViewSet

router = DefaultRouter()
router.register(r'users', ProductViewSet, basename='users')
router.register(r'user-roles', UserRoleAssignmentViewSet, basename='user-roles')

urlpatterns = [path('', include(router.urls))]
