from django.urls import path
from .views import LaptopListCreate, LaptopDetail, LaptopReduceStock, LaptopRestoreStock

urlpatterns = [
    path('laptops/', LaptopListCreate.as_view(), name='laptop-list-create'),
    path('laptops/<int:pk>/', LaptopDetail.as_view(), name='laptop-detail'),
    path('laptops/<int:pk>/reduce-stock/', LaptopReduceStock.as_view(), name='laptop-reduce-stock'),
    path('laptops/<int:pk>/restore-stock/', LaptopRestoreStock.as_view(), name='laptop-restore-stock'),
]
