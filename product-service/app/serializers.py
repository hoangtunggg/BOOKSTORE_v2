from rest_framework import serializers
from .models import Category, Product, ProductImage, ProductVariant, ProductAttribute, Brand, Review, Wishlist


class BrandSerializer(serializers.ModelSerializer):
    product_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Brand
        fields = ['id', 'name', 'slug', 'logo_url', 'description', 'website', 
                  'is_active', 'sort_order', 'product_count', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']
    
    def get_product_count(self, obj):
        return obj.products.filter(status='active').count()


class ReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = ['id', 'product', 'customer_id', 'customer_name', 'rating', 'title',
                  'comment', 'is_verified_purchase', 'is_approved', 'helpful_count',
                  'created_at', 'updated_at']
        read_only_fields = ['is_verified_purchase', 'helpful_count', 'created_at', 'updated_at']


class WishlistSerializer(serializers.ModelSerializer):
    product_detail = serializers.SerializerMethodField()
    
    class Meta:
        model = Wishlist
        fields = ['id', 'customer_id', 'product', 'product_detail', 'created_at']
        read_only_fields = ['created_at']
    
    def get_product_detail(self, obj):
        from .serializers import ProductListSerializer
        return ProductListSerializer(obj.product).data


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ['id', 'product', 'image_url', 'alt_text', 'is_primary', 'sort_order', 'created_at']
        read_only_fields = ['created_at']


class ProductVariantSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductVariant
        fields = ['id', 'product', 'name', 'sku', 'price', 'stock', 'attributes', 
                  'image_url', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']


class ProductAttributeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductAttribute
        fields = ['id', 'product', 'attribute_name', 'attribute_value', 'sort_order']


class CategoryChildSerializer(serializers.ModelSerializer):
    """Serializer for nested children"""
    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'icon', 'image_url', 'level', 'is_active', 'sort_order']


class CategorySerializer(serializers.ModelSerializer):
    children = CategoryChildSerializer(many=True, read_only=True)
    product_count = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'parent', 'image_url', 'icon', 'level', 
                  'is_active', 'sort_order', 'children', 'product_count', 
                  'created_at', 'updated_at']
        read_only_fields = ['level', 'created_at', 'updated_at']

    def get_product_count(self, obj):
        return obj.products.filter(status='active').count()


class CategoryTreeSerializer(serializers.ModelSerializer):
    """Recursive serializer for full category tree"""
    children = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'icon', 'image_url', 'level', 'is_active', 
                  'sort_order', 'children']

    def get_children(self, obj):
        children = obj.children.filter(is_active=True).order_by('sort_order', 'name')
        return CategoryTreeSerializer(children, many=True).data


class ProductListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for product listing"""
    category_name = serializers.CharField(source='category.name', read_only=True)
    brand_name = serializers.CharField(source='brand.name', read_only=True)
    primary_image = serializers.SerializerMethodField()
    current_price = serializers.DecimalField(max_digits=15, decimal_places=2, read_only=True)
    discount_percent = serializers.IntegerField(read_only=True)

    class Meta:
        model = Product
        fields = ['id', 'name', 'slug', 'category', 'category_name', 'brand', 'brand_name',
                  'vendor_id', 'base_price', 'sale_price', 'current_price', 'discount_percent',
                  'stock', 'status', 'is_featured', 'rating_avg', 'rating_count',
                  'primary_image', 'created_at']
        read_only_fields = ['created_at']

    def get_primary_image(self, obj):
        primary = obj.images.filter(is_primary=True).first()
        if not primary:
            primary = obj.images.first()
        if primary:
            return ProductImageSerializer(primary).data
        return None


class ProductSerializer(serializers.ModelSerializer):
    """Full product serializer with all related data"""
    images = ProductImageSerializer(many=True, read_only=True)
    variants = ProductVariantSerializer(many=True, read_only=True)
    attributes = ProductAttributeSerializer(many=True, read_only=True)
    reviews = ReviewSerializer(many=True, read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    brand_name = serializers.CharField(source='brand.name', read_only=True)
    current_price = serializers.DecimalField(max_digits=15, decimal_places=2, read_only=True)
    discount_percent = serializers.IntegerField(read_only=True)

    class Meta:
        model = Product
        fields = ['id', 'vendor_id', 'category', 'category_name', 'brand', 'brand_name',
                  'name', 'slug', 'description', 'short_description', 'base_price', 'sale_price',
                  'current_price', 'discount_percent', 'stock', 'sku', 'status',
                  'is_featured', 'view_count', 'sold_count', 'rating_avg', 
                  'rating_count', 'meta_title', 'meta_description', 'images',
                  'variants', 'attributes', 'reviews', 'created_at', 'updated_at']
        read_only_fields = ['view_count', 'sold_count', 'rating_avg', 'rating_count',
                           'created_at', 'updated_at']


class StockUpdateSerializer(serializers.Serializer):
    """Serializer for stock operations"""
    quantity = serializers.IntegerField(min_value=1)
