from rest_framework import serializers
from .models import Vendor, VendorFollower, VendorBankAccount


class VendorSerializer(serializers.ModelSerializer):
    """Full detail serializer for Vendor"""
    class Meta:
        model = Vendor
        fields = '__all__'


class VendorListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listings"""
    class Meta:
        model = Vendor
        fields = [
            'id', 'user_id', 'shop_name', 'slug', 'description',
            'logo_url', 'city', 'rating_avg', 'rating_count',
            'total_products', 'follower_count', 'status', 'is_verified'
        ]


class VendorCreateSerializer(serializers.ModelSerializer):
    """Serializer for vendor registration"""
    class Meta:
        model = Vendor
        fields = [
            'user_id', 'shop_name', 'slug', 'description',
            'logo_url', 'banner_url', 'phone', 'email',
            'address', 'city', 'business_license', 'tax_code'
        ]


class VendorBankAccountSerializer(serializers.ModelSerializer):
    """Serializer for bank accounts"""
    class Meta:
        model = VendorBankAccount
        fields = '__all__'
        read_only_fields = ['id', 'created_at']


class VendorFollowerSerializer(serializers.ModelSerializer):
    """Serializer for vendor followers"""
    class Meta:
        model = VendorFollower
        fields = '__all__'
        read_only_fields = ['id', 'followed_at']
