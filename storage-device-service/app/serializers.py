from rest_framework import serializers
from .models import StorageDevice

class StorageDeviceListSerializer(serializers.ModelSerializer):
    class Meta:
        model = StorageDevice
        fields = ['id', 'name', 'slug', 'base_price', 'sale_price', 'stock', 'status']

class StorageDeviceDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = StorageDevice
        fields = '__all__'
