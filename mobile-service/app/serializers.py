from rest_framework import serializers
from .models import Mobile

class MobileListSerializer(serializers.ModelSerializer):
    slug = serializers.SerializerMethodField()
    primary_image = serializers.SerializerMethodField()
    brand_name = serializers.CharField(source='brand')

    class Meta:
        model = Mobile
        fields = ['id', 'name', 'slug', 'brand_name', 'base_price', 'sale_price', 'stock', 'status', 'primary_image']

    def get_slug(self, obj):
        return f"mobile-{obj.id}"

    def get_primary_image(self, obj):
        if obj.image_url:
            return {'image_url': obj.image_url}
        return None

class MobileDetailSerializer(serializers.ModelSerializer):
    slug = serializers.SerializerMethodField()
    brand_name = serializers.CharField(source='brand')
    base_price = serializers.DecimalField(source='price', max_digits=12, decimal_places=2, read_only=True)
    sale_price = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    primary_image = serializers.SerializerMethodField()

    class Meta:
        model = Mobile
        fields = [
            'id', 'name', 'slug', 'brand', 'brand_name', 'processor', 'ram', 'storage',
            'screen_size', 'camera', 'battery', 'price', 'base_price', 'sale_price',
            'stock', 'status', 'description', 'image_url', 'primary_image', 'created_at', 'updated_at'
        ]

    def get_slug(self, obj):
        return f"mobile-{obj.id}"

    def get_sale_price(self, _obj):
        return None

    def get_status(self, obj):
        return 'active' if obj.stock > 0 else 'inactive'

    def get_primary_image(self, obj):
        if obj.image_url:
            return {'image_url': obj.image_url}
        return None
