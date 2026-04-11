from rest_framework import viewsets
from .models import Accessory
from .serializers import AccessoryListSerializer, AccessoryDetailSerializer

class ProductViewSet(viewsets.ModelViewSet):
    queryset = Accessory.objects.all().order_by('-created_at')

    def get_serializer_class(self):
        if self.action == 'list':
            return AccessoryListSerializer
        return AccessoryDetailSerializer
