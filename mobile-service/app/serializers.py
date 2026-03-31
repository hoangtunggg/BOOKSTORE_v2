from rest_framework import serializers
from .models import Mobile

class MobileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Mobile
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']

class MobileCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Mobile
        fields = ['name', 'brand', 'processor', 'ram', 'storage', 'screen_size', 'camera', 'battery', 'price', 'stock', 'description', 'image_url']
