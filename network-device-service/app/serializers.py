from rest_framework import serializers
from .models import NetworkDevice

class NetworkDeviceListSerializer(serializers.ModelSerializer):
    class Meta:
        model = NetworkDevice
        fields = ['id', 'name', 'slug', 'base_price', 'sale_price', 'stock', 'status']

class NetworkDeviceDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = NetworkDevice
        fields = '__all__'
