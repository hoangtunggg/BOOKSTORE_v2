from rest_framework import serializers
from .models import Appliance

class ApplianceListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Appliance
        fields = ['id', 'name', 'slug', 'base_price', 'sale_price', 'stock', 'status']

class ApplianceDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Appliance
        fields = '__all__'
