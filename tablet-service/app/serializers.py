from rest_framework import serializers
from .models import Tablet

class TabletListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tablet
        fields = ['id', 'name', 'slug', 'base_price', 'sale_price', 'stock', 'status']

class TabletDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tablet
        fields = '__all__'
