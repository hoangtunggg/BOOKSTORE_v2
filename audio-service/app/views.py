from rest_framework import viewsets
from .models import AudioDevice
from .serializers import AudioDeviceListSerializer, AudioDeviceDetailSerializer

class ProductViewSet(viewsets.ModelViewSet):
    queryset = AudioDevice.objects.all().order_by('-created_at')

    def get_serializer_class(self):
        if self.action == 'list':
            return AudioDeviceListSerializer
        return AudioDeviceDetailSerializer
