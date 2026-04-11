from rest_framework import serializers
from .models import Smartwatch

class SmartwatchListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Smartwatch
        fields = ['id', 'name', 'slug', 'base_price', 'sale_price', 'stock', 'status']

class SmartwatchDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Smartwatch
        fields = '__all__'
