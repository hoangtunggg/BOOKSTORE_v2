from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Laptop
from .serializers import LaptopSerializer, LaptopCreateSerializer


class LaptopListCreate(APIView):
    """List all laptops or create a new laptop"""

    def get(self, request):
        laptops = Laptop.objects.all()

        # Filtering
        q = request.query_params.get('q')
        if q:
            laptops = laptops.filter(name__icontains=q) | laptops.filter(brand__icontains=q)

        brand = request.query_params.get('brand')
        if brand:
            laptops = laptops.filter(brand__iexact=brand)

        min_price = request.query_params.get('min_price')
        if min_price:
            laptops = laptops.filter(price__gte=min_price)

        max_price = request.query_params.get('max_price')
        if max_price:
            laptops = laptops.filter(price__lte=max_price)

        in_stock = request.query_params.get('in_stock')
        if in_stock == 'true':
            laptops = laptops.filter(stock__gt=0)

        serializer = LaptopSerializer(laptops, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = LaptopCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        laptop = Laptop.objects.create(**serializer.validated_data)
        return Response(LaptopSerializer(laptop).data, status=status.HTTP_201_CREATED)


class LaptopDetail(APIView):
    """Get, update or delete a laptop"""

    def get(self, request, pk):
        try:
            laptop = Laptop.objects.get(pk=pk)
        except Laptop.DoesNotExist:
            return Response({'error': 'Laptop not found'}, status=status.HTTP_404_NOT_FOUND)

        serializer = LaptopSerializer(laptop)
        return Response(serializer.data)

    def patch(self, request, pk):
        try:
            laptop = Laptop.objects.get(pk=pk)
        except Laptop.DoesNotExist:
            return Response({'error': 'Laptop not found'}, status=status.HTTP_404_NOT_FOUND)

        data = request.data
        for field in ['name', 'brand', 'processor', 'ram', 'storage', 'screen_size', 'graphics', 'price', 'stock', 'description', 'image_url']:
            if field in data:
                setattr(laptop, field, data[field])

        laptop.save()
        return Response(LaptopSerializer(laptop).data)

    def delete(self, request, pk):
        try:
            laptop = Laptop.objects.get(pk=pk)
        except Laptop.DoesNotExist:
            return Response({'error': 'Laptop not found'}, status=status.HTTP_404_NOT_FOUND)

        laptop.delete()
        return Response({'message': 'Laptop deleted'}, status=status.HTTP_204_NO_CONTENT)


class LaptopReduceStock(APIView):
    """Reduce laptop stock (called during checkout)"""

    def post(self, request, pk):
        try:
            laptop = Laptop.objects.get(pk=pk)
        except Laptop.DoesNotExist:
            return Response({'error': 'Laptop not found'}, status=status.HTTP_404_NOT_FOUND)

        quantity = request.data.get('quantity', 1)
        if laptop.stock < quantity:
            return Response({'error': 'Insufficient stock'}, status=status.HTTP_400_BAD_REQUEST)

        laptop.stock -= quantity
        laptop.save()
        return Response({'message': 'Stock reduced', 'new_stock': laptop.stock})


class LaptopRestoreStock(APIView):
    """Restore laptop stock (called when order is cancelled)"""

    def post(self, request, pk):
        try:
            laptop = Laptop.objects.get(pk=pk)
        except Laptop.DoesNotExist:
            return Response({'error': 'Laptop not found'}, status=status.HTTP_404_NOT_FOUND)

        quantity = request.data.get('quantity', 1)
        laptop.stock += quantity
        laptop.save()
        return Response({'message': 'Stock restored', 'new_stock': laptop.stock})
