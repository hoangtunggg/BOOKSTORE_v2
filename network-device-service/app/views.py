from rest_framework import viewsets
from .models import NetworkDevice
from .serializers import NetworkDeviceListSerializer, NetworkDeviceDetailSerializer

class ProductViewSet(viewsets.ModelViewSet):
    queryset = NetworkDevice.objects.all().order_by('-created_at')

    def get_serializer_class(self):
        if self.action == 'list':
            return NetworkDeviceListSerializer
        return NetworkDeviceDetailSerializer
