from rest_framework import serializers
from .models import Accessory

class AccessoryListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Accessory
        fields = ['id', 'name', 'slug', 'base_price', 'sale_price', 'stock', 'status']

class AccessoryDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Accessory
        fields = '__all__'
