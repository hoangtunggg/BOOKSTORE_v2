import requests
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Cart, CartItem
from .serializers import CartSerializer, AddCartItemSerializer


def get_product_info(product_type, product_id):
    """Get product info from laptop or mobile service"""
    try:
        if product_type == 'laptop':
            url = f"{settings.LAPTOP_SERVICE_URL}/laptops/{product_id}/"
        else:
            url = f"{settings.MOBILE_SERVICE_URL}/mobiles/{product_id}/"

        response = requests.get(url, timeout=3)
        if response.status_code == 200:
            return response.json()
    except Exception:
        pass
    return None


class CartView(APIView):
    """Get or create cart for a customer"""

    def get(self, request, customer_id):
        cart, created = Cart.objects.get_or_create(customer_id=customer_id)
        serializer = CartSerializer(cart)
        return Response(serializer.data)


class CartCreate(APIView):
    """Create a cart for a customer"""

    def post(self, request):
        customer_id = request.data.get('customer_id')
        if not customer_id:
            return Response({'error': 'customer_id is required'}, status=status.HTTP_400_BAD_REQUEST)

        cart, created = Cart.objects.get_or_create(customer_id=customer_id)
        serializer = CartSerializer(cart)
        return Response(serializer.data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class AddCartItem(APIView):
    """Add item to cart"""

    def post(self, request):
        serializer = AddCartItemSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        customer_id = serializer.validated_data['customer_id']
        product_id = serializer.validated_data['product_id']
        product_type = serializer.validated_data['product_type']
        quantity = serializer.validated_data['quantity']

        # Verify product exists and has stock
        product = get_product_info(product_type, product_id)
        if not product:
            return Response({'error': 'Product not found'}, status=status.HTTP_404_NOT_FOUND)

        if product.get('stock', 0) < quantity:
            return Response({'error': 'Insufficient stock'}, status=status.HTTP_400_BAD_REQUEST)

        # Get or create cart
        cart, _ = Cart.objects.get_or_create(customer_id=customer_id)

        # Check if item already exists in cart
        try:
            item = CartItem.objects.get(cart=cart, product_id=product_id, product_type=product_type)
            item.quantity += quantity
            item.save()
        except CartItem.DoesNotExist:
            item = CartItem.objects.create(
                cart=cart,
                product_id=product_id,
                product_type=product_type,
                quantity=quantity
            )

        return Response({
            'message': 'Item added to cart',
            'item': {
                'id': item.id,
                'product_id': item.product_id,
                'product_type': item.product_type,
                'quantity': item.quantity
            }
        }, status=status.HTTP_201_CREATED)


class UpdateCartItem(APIView):
    """Update cart item quantity"""

    def patch(self, request, cart_id, product_type, product_id):
        try:
            cart = Cart.objects.get(id=cart_id)
            item = CartItem.objects.get(cart=cart, product_id=product_id, product_type=product_type)
        except (Cart.DoesNotExist, CartItem.DoesNotExist):
            return Response({'error': 'Item not found'}, status=status.HTTP_404_NOT_FOUND)

        quantity = request.data.get('quantity')
        if quantity is not None:
            if quantity <= 0:
                item.delete()
                return Response({'message': 'Item removed from cart'})
            item.quantity = quantity
            item.save()

        return Response({
            'message': 'Item updated',
            'item': {
                'id': item.id,
                'product_id': item.product_id,
                'product_type': item.product_type,
                'quantity': item.quantity
            }
        })


class DeleteCartItem(APIView):
    """Remove item from cart"""

    def delete(self, request, cart_id, product_type, product_id):
        try:
            cart = Cart.objects.get(id=cart_id)
            item = CartItem.objects.get(cart=cart, product_id=product_id, product_type=product_type)
        except (Cart.DoesNotExist, CartItem.DoesNotExist):
            return Response({'error': 'Item not found'}, status=status.HTTP_404_NOT_FOUND)

        item.delete()
        return Response({'message': 'Item removed from cart'}, status=status.HTTP_204_NO_CONTENT)


class ClearCart(APIView):
    """Clear all items from cart"""

    def delete(self, request, customer_id):
        try:
            cart = Cart.objects.get(customer_id=customer_id)
        except Cart.DoesNotExist:
            return Response({'error': 'Cart not found'}, status=status.HTTP_404_NOT_FOUND)

        cart.items.all().delete()
        return Response({'message': 'Cart cleared'}, status=status.HTTP_204_NO_CONTENT)
