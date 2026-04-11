from rest_framework import serializers
from .models import AudioDevice

class AudioDeviceListSerializer(serializers.ModelSerializer):
    class Meta:
        model = AudioDevice
        fields = ['id', 'name', 'slug', 'base_price', 'sale_price', 'stock', 'status']

class AudioDeviceDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = AudioDevice
        fields = '__all__'
