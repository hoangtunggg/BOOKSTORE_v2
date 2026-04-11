from rest_framework import serializers
from .models import CategoryMetadata, Brand, AttributeDefinition

class CategoryMetadataSerializer(serializers.ModelSerializer):
    class Meta:
        model = CategoryMetadata
        fields = '__all__'

class BrandSerializer(serializers.ModelSerializer):
    class Meta:
        model = Brand
        fields = '__all__'

class AttributeDefinitionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AttributeDefinition
        fields = '__all__'
