from django.urls import path
from .views import CustomerListCreate, CustomerDetail, CustomerLogin

urlpatterns = [
    path('customers/', CustomerListCreate.as_view(), name='customer-list-create'),
    path('customers/login/', CustomerLogin.as_view(), name='customer-login'),
    path('customers/<int:pk>/', CustomerDetail.as_view(), name='customer-detail'),
]
