import random
import string
import requests
from decimal import Decimal
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Order, OrderItem
from .serializers import OrderSerializer, CreateOrderSerializer


def generate_tracking_number():
    """Generate a tracking number like VN1234567890"""
    chars = string.ascii_uppercase + string.digits
    return 'VN' + ''.join(random.choices(chars, k=10))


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


def reduce_product_stock(product_type, product_id, quantity):
    """Reduce stock for product"""
    try:
        if product_type == 'laptop':
            url = f"{settings.LAPTOP_SERVICE_URL}/laptops/{product_id}/reduce-stock/"
        else:
            url = f"{settings.MOBILE_SERVICE_URL}/mobiles/{product_id}/reduce-stock/"

        response = requests.post(url, json={'quantity': quantity}, timeout=3)
        return response.status_code == 200
    except Exception:
        return False


def restore_product_stock(product_type, product_id, quantity):
    """Restore stock for product (on order cancellation)"""
    try:
        if product_type == 'laptop':
            url = f"{settings.LAPTOP_SERVICE_URL}/laptops/{product_id}/restore-stock/"
        else:
            url = f"{settings.MOBILE_SERVICE_URL}/mobiles/{product_id}/restore-stock/"

        response = requests.post(url, json={'quantity': quantity}, timeout=3)
        return response.status_code == 200
    except Exception:
        return False


class OrderListCreate(APIView):
    """List all orders or create a new order"""

    def get(self, request):
        orders = Order.objects.all()
        serializer = OrderSerializer(orders, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = CreateOrderSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        customer_id = serializer.validated_data['customer_id']
        shipping_address = serializer.validated_data['shipping_address']
        payment_method = serializer.validated_data['payment_method']
        note = serializer.validated_data.get('note', '')
        items_data = serializer.validated_data['items']

        if not items_data:
            return Response({'error': 'No items in order'}, status=status.HTTP_400_BAD_REQUEST)

        # Validate all items and calculate total
        total_price = Decimal('0')
        validated_items = []

        for item in items_data:
            product_id = item.get('product_id')
            product_type = item.get('product_type')
            quantity = item.get('quantity', 1)

            product = get_product_info(product_type, product_id)
            if not product:
                return Response({'error': f'Product {product_type} {product_id} not found'}, status=status.HTTP_404_NOT_FOUND)

            if product.get('stock', 0) < quantity:
                return Response({'error': f'Insufficient stock for {product.get("name")}'}, status=status.HTTP_400_BAD_REQUEST)

            price = Decimal(str(product.get('price', 0)))
            total_price += price * quantity
            validated_items.append({
                'product_id': product_id,
                'product_type': product_type,
                'product_name': product.get('name', ''),
                'quantity': quantity,
                'price': price
            })

        # Reduce stock for all items
        for item in validated_items:
            if not reduce_product_stock(item['product_type'], item['product_id'], item['quantity']):
                # Rollback - restore stock for items that were already reduced
                for restored_item in validated_items:
                    if restored_item == item:
                        break
                    restore_product_stock(restored_item['product_type'], restored_item['product_id'], restored_item['quantity'])
                return Response({'error': 'Failed to reduce stock'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # Create order
        shipping_fee = Decimal('30000')
        order = Order.objects.create(
            customer_id=customer_id,
            total_price=total_price,
            shipping_fee=shipping_fee,
            grand_total=total_price + shipping_fee,
            status='pending',
            payment_method=payment_method,
            payment_status='unpaid',
            shipping_address=shipping_address,
            tracking_number=generate_tracking_number(),
            note=note
        )

        # Create order items
        for item in validated_items:
            OrderItem.objects.create(
                order=order,
                product_id=item['product_id'],
                product_type=item['product_type'],
                product_name=item['product_name'],
                quantity=item['quantity'],
                price=item['price']
            )

        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class OrderDetail(APIView):
    """Get, update or cancel an order"""

    def get(self, request, pk):
        try:
            order = Order.objects.get(pk=pk)
        except Order.DoesNotExist:
            return Response({'error': 'Order not found'}, status=status.HTTP_404_NOT_FOUND)

        serializer = OrderSerializer(order)
        return Response(serializer.data)

    def patch(self, request, pk):
        try:
            order = Order.objects.get(pk=pk)
        except Order.DoesNotExist:
            return Response({'error': 'Order not found'}, status=status.HTTP_404_NOT_FOUND)

        data = request.data
        if 'status' in data:
            order.status = data['status']
        if 'payment_status' in data:
            order.payment_status = data['payment_status']

        order.save()
        return Response(OrderSerializer(order).data)

    def delete(self, request, pk):
        """Cancel an order"""
        try:
            order = Order.objects.get(pk=pk)
        except Order.DoesNotExist:
            return Response({'error': 'Order not found'}, status=status.HTTP_404_NOT_FOUND)

        if order.status not in ['pending', 'confirmed']:
            return Response({'error': 'Cannot cancel order in current status'}, status=status.HTTP_400_BAD_REQUEST)

        # Restore stock for all items
        for item in order.items.all():
            restore_product_stock(item.product_type, item.product_id, item.quantity)

        order.status = 'cancelled'
        order.save()

        return Response({'message': 'Order cancelled', 'order': OrderSerializer(order).data})


class CustomerOrders(APIView):
    """Get orders for a specific customer"""

    def get(self, request, customer_id):
        orders = Order.objects.filter(customer_id=customer_id)
        serializer = OrderSerializer(orders, many=True)
        return Response(serializer.data)
