from rest_framework import viewsets
from .models import CategoryMetadata, Brand, AttributeDefinition
from .serializers import CategoryMetadataSerializer, BrandSerializer, AttributeDefinitionSerializer

class CategoryMetadataViewSet(viewsets.ModelViewSet):
    queryset = CategoryMetadata.objects.all().order_by('name')
    serializer_class = CategoryMetadataSerializer

class BrandViewSet(viewsets.ModelViewSet):
    queryset = Brand.objects.all().order_by('name')
    serializer_class = BrandSerializer

class AttributeDefinitionViewSet(viewsets.ModelViewSet):
    queryset = AttributeDefinition.objects.all().order_by('sort_order', 'name')
    serializer_class = AttributeDefinitionSerializer
