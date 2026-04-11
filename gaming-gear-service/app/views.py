from rest_framework import viewsets
from .models import GamingGear
from .serializers import GamingGearListSerializer, GamingGearDetailSerializer

class ProductViewSet(viewsets.ModelViewSet):
    queryset = GamingGear.objects.all().order_by('-created_at')

    def get_serializer_class(self):
        if self.action == 'list':
            return GamingGearListSerializer
        return GamingGearDetailSerializer
