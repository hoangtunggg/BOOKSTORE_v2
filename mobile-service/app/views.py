from rest_framework import viewsets
from .models import Mobile
from .serializers import MobileListSerializer, MobileDetailSerializer

class ProductViewSet(viewsets.ModelViewSet):
    queryset = Mobile.objects.all().order_by('-created_at')

    def get_serializer_class(self):
        if self.action == 'list':
            return MobileListSerializer
        return MobileDetailSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.query_params.get('q')
        if q:
            qs = qs.filter(name__icontains=q)
        return qs
