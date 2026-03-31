from rest_framework import serializers
from .models import Laptop

class LaptopSerializer(serializers.ModelSerializer):
    class Meta:
        model = Laptop
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']

class LaptopCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Laptop
        fields = ['name', 'brand', 'processor', 'ram', 'storage', 'screen_size', 'graphics', 'price', 'stock', 'description', 'image_url']
