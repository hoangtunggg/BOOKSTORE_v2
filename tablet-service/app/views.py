from rest_framework import viewsets
from .models import Tablet
from .serializers import TabletListSerializer, TabletDetailSerializer

class ProductViewSet(viewsets.ModelViewSet):
    queryset = Tablet.objects.all().order_by('-created_at')

    def get_serializer_class(self):
        if self.action == 'list':
            return TabletListSerializer
        return TabletDetailSerializer
