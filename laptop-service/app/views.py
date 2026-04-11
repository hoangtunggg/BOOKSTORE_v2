from rest_framework import viewsets
from .models import Laptop
from .serializers import LaptopListSerializer, LaptopDetailSerializer

class ProductViewSet(viewsets.ModelViewSet):
    queryset = Laptop.objects.all().order_by('-created_at')

    def get_serializer_class(self):
        if self.action == 'list':
            return LaptopListSerializer
        return LaptopDetailSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.query_params.get('q')
        if q:
            qs = qs.filter(name__icontains=q)
        return qs
