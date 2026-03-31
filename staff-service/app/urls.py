from django.urls import path
from .views import StaffListCreate, StaffDetail, StaffLogin

urlpatterns = [
    path('staff/', StaffListCreate.as_view(), name='staff-list-create'),
    path('staff/login/', StaffLogin.as_view(), name='staff-login'),
    path('staff/<int:pk>/', StaffDetail.as_view(), name='staff-detail'),
]
