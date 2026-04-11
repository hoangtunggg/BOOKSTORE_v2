from rest_framework import viewsets
from .models import CameraDevice
from .serializers import CameraDeviceListSerializer, CameraDeviceDetailSerializer

class ProductViewSet(viewsets.ModelViewSet):
    queryset = CameraDevice.objects.all().order_by('-created_at')

    def get_serializer_class(self):
        if self.action == 'list':
            return CameraDeviceListSerializer
        return CameraDeviceDetailSerializer
