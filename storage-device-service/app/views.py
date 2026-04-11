from rest_framework import viewsets
from .models import StorageDevice
from .serializers import StorageDeviceListSerializer, StorageDeviceDetailSerializer

class ProductViewSet(viewsets.ModelViewSet):
    queryset = StorageDevice.objects.all().order_by('-created_at')

    def get_serializer_class(self):
        if self.action == 'list':
            return StorageDeviceListSerializer
        return StorageDeviceDetailSerializer
