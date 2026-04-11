from rest_framework import serializers
from .models import GamingGear

class GamingGearListSerializer(serializers.ModelSerializer):
    class Meta:
        model = GamingGear
        fields = ['id', 'name', 'slug', 'base_price', 'sale_price', 'stock', 'status']

class GamingGearDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = GamingGear
        fields = '__all__'
