from rest_framework import serializers
from .models import OfficeDevice

class OfficeDeviceListSerializer(serializers.ModelSerializer):
    class Meta:
        model = OfficeDevice
        fields = ['id', 'name', 'slug', 'base_price', 'sale_price', 'stock', 'status']

class OfficeDeviceDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = OfficeDevice
        fields = '__all__'
