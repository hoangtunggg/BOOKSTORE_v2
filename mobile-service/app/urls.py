from django.urls import path
from .views import MobileListCreate, MobileDetail, MobileReduceStock, MobileRestoreStock

urlpatterns = [
    path('mobiles/', MobileListCreate.as_view(), name='mobile-list-create'),
    path('mobiles/<int:pk>/', MobileDetail.as_view(), name='mobile-detail'),
    path('mobiles/<int:pk>/reduce-stock/', MobileReduceStock.as_view(), name='mobile-reduce-stock'),
    path('mobiles/<int:pk>/restore-stock/', MobileRestoreStock.as_view(), name='mobile-restore-stock'),
]
