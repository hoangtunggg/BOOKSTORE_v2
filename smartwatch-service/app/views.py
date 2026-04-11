from rest_framework import viewsets
from .models import Smartwatch
from .serializers import SmartwatchListSerializer, SmartwatchDetailSerializer

class ProductViewSet(viewsets.ModelViewSet):
    queryset = Smartwatch.objects.all().order_by('-created_at')

    def get_serializer_class(self):
        if self.action == 'list':
            return SmartwatchListSerializer
        return SmartwatchDetailSerializer
