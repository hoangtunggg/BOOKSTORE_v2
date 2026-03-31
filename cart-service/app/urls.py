from django.urls import path
from .views import CartView, CartCreate, AddCartItem, UpdateCartItem, DeleteCartItem, ClearCart

urlpatterns = [
    path('carts/', CartCreate.as_view(), name='cart-create'),
    path('carts/<int:customer_id>/', CartView.as_view(), name='cart-view'),
    path('carts/<int:customer_id>/clear/', ClearCart.as_view(), name='cart-clear'),
    path('cart-items/', AddCartItem.as_view(), name='add-cart-item'),
    path('cart-items/<int:cart_id>/<str:product_type>/<int:product_id>/', DeleteCartItem.as_view(), name='delete-cart-item'),
    path('cart-items/<int:cart_id>/<str:product_type>/<int:product_id>/update/', UpdateCartItem.as_view(), name='update-cart-item'),
]
