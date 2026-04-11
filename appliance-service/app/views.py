from rest_framework import viewsets
from .models import Appliance
from .serializers import ApplianceListSerializer, ApplianceDetailSerializer

class ProductViewSet(viewsets.ModelViewSet):
    queryset = Appliance.objects.all().order_by('-created_at')

    def get_serializer_class(self):
        if self.action == 'list':
            return ApplianceListSerializer
        return ApplianceDetailSerializer
