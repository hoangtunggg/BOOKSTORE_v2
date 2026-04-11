from rest_framework import serializers
from .models import CameraDevice

class CameraDeviceListSerializer(serializers.ModelSerializer):
    class Meta:
        model = CameraDevice
        fields = ['id', 'name', 'slug', 'base_price', 'sale_price', 'stock', 'status']

class CameraDeviceDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = CameraDevice
        fields = '__all__'
