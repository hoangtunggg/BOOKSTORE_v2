from django.urls import path
from .views import OrderListCreate, OrderDetail, CustomerOrders

urlpatterns = [
    path('orders/', OrderListCreate.as_view(), name='order-list-create'),
    path('orders/<int:pk>/', OrderDetail.as_view(), name='order-detail'),
    path('orders/customer/<int:customer_id>/', CustomerOrders.as_view(), name='customer-orders'),
]
