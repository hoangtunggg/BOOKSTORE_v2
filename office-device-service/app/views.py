from rest_framework import viewsets
from .models import OfficeDevice
from .serializers import OfficeDeviceListSerializer, OfficeDeviceDetailSerializer

class ProductViewSet(viewsets.ModelViewSet):
    queryset = OfficeDevice.objects.all().order_by('-created_at')

    def get_serializer_class(self):
        if self.action == 'list':
            return OfficeDeviceListSerializer
        return OfficeDeviceDetailSerializer
