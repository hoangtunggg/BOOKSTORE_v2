from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Mobile
from .serializers import MobileSerializer, MobileCreateSerializer


class MobileListCreate(APIView):
    """List all mobiles or create a new mobile"""

    def get(self, request):
        mobiles = Mobile.objects.all()

        # Filtering
        q = request.query_params.get('q')
        if q:
            mobiles = mobiles.filter(name__icontains=q) | mobiles.filter(brand__icontains=q)

        brand = request.query_params.get('brand')
        if brand:
            mobiles = mobiles.filter(brand__iexact=brand)

        min_price = request.query_params.get('min_price')
        if min_price:
            mobiles = mobiles.filter(price__gte=min_price)

        max_price = request.query_params.get('max_price')
        if max_price:
            mobiles = mobiles.filter(price__lte=max_price)

        in_stock = request.query_params.get('in_stock')
        if in_stock == 'true':
            mobiles = mobiles.filter(stock__gt=0)

        serializer = MobileSerializer(mobiles, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = MobileCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        mobile = Mobile.objects.create(**serializer.validated_data)
        return Response(MobileSerializer(mobile).data, status=status.HTTP_201_CREATED)


class MobileDetail(APIView):
    """Get, update or delete a mobile"""

    def get(self, request, pk):
        try:
            mobile = Mobile.objects.get(pk=pk)
        except Mobile.DoesNotExist:
            return Response({'error': 'Mobile not found'}, status=status.HTTP_404_NOT_FOUND)

        serializer = MobileSerializer(mobile)
        return Response(serializer.data)

    def patch(self, request, pk):
        try:
            mobile = Mobile.objects.get(pk=pk)
        except Mobile.DoesNotExist:
            return Response({'error': 'Mobile not found'}, status=status.HTTP_404_NOT_FOUND)

        data = request.data
        for field in ['name', 'brand', 'processor', 'ram', 'storage', 'screen_size', 'camera', 'battery', 'price', 'stock', 'description', 'image_url']:
            if field in data:
                setattr(mobile, field, data[field])

        mobile.save()
        return Response(MobileSerializer(mobile).data)

    def delete(self, request, pk):
        try:
            mobile = Mobile.objects.get(pk=pk)
        except Mobile.DoesNotExist:
            return Response({'error': 'Mobile not found'}, status=status.HTTP_404_NOT_FOUND)

        mobile.delete()
        return Response({'message': 'Mobile deleted'}, status=status.HTTP_204_NO_CONTENT)


class MobileReduceStock(APIView):
    """Reduce mobile stock (called during checkout)"""

    def post(self, request, pk):
        try:
            mobile = Mobile.objects.get(pk=pk)
        except Mobile.DoesNotExist:
            return Response({'error': 'Mobile not found'}, status=status.HTTP_404_NOT_FOUND)

        quantity = request.data.get('quantity', 1)
        if mobile.stock < quantity:
            return Response({'error': 'Insufficient stock'}, status=status.HTTP_400_BAD_REQUEST)

        mobile.stock -= quantity
        mobile.save()
        return Response({'message': 'Stock reduced', 'new_stock': mobile.stock})


class MobileRestoreStock(APIView):
    """Restore mobile stock (called when order is cancelled)"""

    def post(self, request, pk):
        try:
            mobile = Mobile.objects.get(pk=pk)
        except Mobile.DoesNotExist:
            return Response({'error': 'Mobile not found'}, status=status.HTTP_404_NOT_FOUND)

        quantity = request.data.get('quantity', 1)
        mobile.stock += quantity
        mobile.save()
        return Response({'message': 'Stock restored', 'new_stock': mobile.stock})
