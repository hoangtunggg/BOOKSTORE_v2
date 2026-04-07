from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Q, Avg, Count
from django.db import transaction, models
from .models import Category, Product, ProductImage, ProductVariant, ProductAttribute, Brand, Review, Wishlist
from .serializers import (
    CategorySerializer, CategoryTreeSerializer, ProductSerializer, 
    ProductListSerializer, ProductImageSerializer, ProductVariantSerializer,
    ProductAttributeSerializer, StockUpdateSerializer, BrandSerializer,
    ReviewSerializer, WishlistSerializer
)


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    def get_queryset(self):
        queryset = Category.objects.all()
        # By default, list only root categories
        if self.action == 'list':
            queryset = queryset.filter(parent__isnull=True)
        return queryset.order_by('sort_order', 'name')

    @action(detail=False, methods=['get'])
    def tree(self, request):
        """Get full category tree"""
        root_categories = Category.objects.filter(
            parent__isnull=True, 
            is_active=True
        ).order_by('sort_order', 'name')
        serializer = CategoryTreeSerializer(root_categories, many=True)
        return Response(serializer.data)

    def retrieve(self, request, *args, **kwargs):
        """Get category detail with products"""
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        data = serializer.data
        
        # Include products in this category
        products = Product.objects.filter(
            category=instance, 
            status='active'
        ).order_by('-created_at')[:20]
        data['products'] = ProductListSerializer(products, many=True).data
        
        return Response(data)


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    
    def get_serializer_class(self):
        if self.action == 'list':
            return ProductListSerializer
        return ProductSerializer

    def get_queryset(self):
        queryset = Product.objects.all()
        
        # Filter by category
        category = self.request.query_params.get('category')
        if category:
            queryset = queryset.filter(category_id=category)
        
        # Filter by vendor
        vendor_id = self.request.query_params.get('vendor_id')
        if vendor_id:
            queryset = queryset.filter(vendor_id=vendor_id)
        
        # Filter by price range
        min_price = self.request.query_params.get('min_price')
        if min_price:
            queryset = queryset.filter(base_price__gte=min_price)
        
        max_price = self.request.query_params.get('max_price')
        if max_price:
            queryset = queryset.filter(base_price__lte=max_price)
        
        # Filter by status
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Filter by featured
        is_featured = self.request.query_params.get('is_featured')
        if is_featured:
            queryset = queryset.filter(is_featured=is_featured.lower() == 'true')
        
        # Search query
        q = self.request.query_params.get('q')
        if q:
            queryset = queryset.filter(
                Q(name__icontains=q) | 
                Q(description__icontains=q) |
                Q(sku__icontains=q)
            )
        
        return queryset.order_by('-created_at')

    @action(detail=True, methods=['post'])
    def reduce_stock(self, request, pk=None):
        """Reduce product stock for orders"""
        product = self.get_object()
        serializer = StockUpdateSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        quantity = serializer.validated_data['quantity']
        
        with transaction.atomic():
            product = Product.objects.select_for_update().get(pk=pk)
            if product.stock < quantity:
                return Response(
                    {'error': 'Insufficient stock', 'available': product.stock},
                    status=status.HTTP_400_BAD_REQUEST
                )
            product.stock -= quantity
            product.sold_count += quantity
            if product.stock == 0:
                product.status = 'out_of_stock'
            product.save()
        
        return Response({
            'message': 'Stock reduced successfully',
            'new_stock': product.stock
        })

    @action(detail=True, methods=['post'])
    def restore_stock(self, request, pk=None):
        """Restore product stock for cancellations"""
        product = self.get_object()
        serializer = StockUpdateSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        quantity = serializer.validated_data['quantity']
        
        with transaction.atomic():
            product = Product.objects.select_for_update().get(pk=pk)
            product.stock += quantity
            if product.status == 'out_of_stock' and product.stock > 0:
                product.status = 'active'
            product.save()
        
        return Response({
            'message': 'Stock restored successfully',
            'new_stock': product.stock
        })

    @action(detail=True, methods=['post'])
    def increment_view(self, request, pk=None):
        """Increment product view count"""
        product = self.get_object()
        product.view_count += 1
        product.save(update_fields=['view_count'])
        return Response({'view_count': product.view_count})

    @action(detail=False, methods=['get'])
    def featured(self, request):
        """Get featured products"""
        products = Product.objects.filter(
            is_featured=True, 
            status='active'
        ).order_by('-created_at')[:12]
        serializer = ProductListSerializer(products, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='by-vendor/(?P<vendor_id>[^/.]+)')
    def by_vendor(self, request, vendor_id=None):
        """Get products by vendor"""
        products = Product.objects.filter(vendor_id=vendor_id).order_by('-created_at')
        
        # Apply pagination
        page = self.paginate_queryset(products)
        if page is not None:
            serializer = ProductListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = ProductListSerializer(products, many=True)
        return Response(serializer.data)


class ProductImageViewSet(viewsets.ModelViewSet):
    queryset = ProductImage.objects.all()
    serializer_class = ProductImageSerializer

    def get_queryset(self):
        queryset = ProductImage.objects.all()
        product_id = self.request.query_params.get('product')
        if product_id:
            queryset = queryset.filter(product_id=product_id)
        return queryset.order_by('sort_order')

    def perform_create(self, serializer):
        instance = serializer.save()
        # If this is the first image or set as primary, unset other primaries
        if instance.is_primary:
            ProductImage.objects.filter(
                product=instance.product
            ).exclude(pk=instance.pk).update(is_primary=False)

    def perform_update(self, serializer):
        instance = serializer.save()
        if instance.is_primary:
            ProductImage.objects.filter(
                product=instance.product
            ).exclude(pk=instance.pk).update(is_primary=False)


class ProductVariantViewSet(viewsets.ModelViewSet):
    queryset = ProductVariant.objects.all()
    serializer_class = ProductVariantSerializer

    def get_queryset(self):
        queryset = ProductVariant.objects.all()
        product_id = self.request.query_params.get('product')
        if product_id:
            queryset = queryset.filter(product_id=product_id)
        return queryset

    @action(detail=True, methods=['post'])
    def reduce_stock(self, request, pk=None):
        """Reduce variant stock"""
        variant = self.get_object()
        serializer = StockUpdateSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        quantity = serializer.validated_data['quantity']
        
        with transaction.atomic():
            variant = ProductVariant.objects.select_for_update().get(pk=pk)
            if variant.stock < quantity:
                return Response(
                    {'error': 'Insufficient stock', 'available': variant.stock},
                    status=status.HTTP_400_BAD_REQUEST
                )
            variant.stock -= quantity
            variant.save()
            
            # Update product sold count
            variant.product.sold_count += quantity
            variant.product.save(update_fields=['sold_count'])
        
        return Response({
            'message': 'Variant stock reduced successfully',
            'new_stock': variant.stock
        })

    @action(detail=True, methods=['post'])
    def restore_stock(self, request, pk=None):
        """Restore variant stock"""
        variant = self.get_object()
        serializer = StockUpdateSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        quantity = serializer.validated_data['quantity']
        
        with transaction.atomic():
            variant = ProductVariant.objects.select_for_update().get(pk=pk)
            variant.stock += quantity
            variant.save()
        
        return Response({
            'message': 'Variant stock restored successfully',
            'new_stock': variant.stock
        })


class ProductAttributeViewSet(viewsets.ModelViewSet):
    queryset = ProductAttribute.objects.all()
    serializer_class = ProductAttributeSerializer

    def get_queryset(self):
        queryset = ProductAttribute.objects.all()
        product_id = self.request.query_params.get('product')
        if product_id:
            queryset = queryset.filter(product_id=product_id)
        return queryset.order_by('sort_order')


class BrandViewSet(viewsets.ModelViewSet):
    """Brand CRUD operations"""
    queryset = Brand.objects.filter(is_active=True)
    serializer_class = BrandSerializer
    lookup_field = 'slug'

    def get_queryset(self):
        queryset = Brand.objects.all()
        if self.action == 'list':
            queryset = queryset.filter(is_active=True)
        return queryset.order_by('sort_order', 'name')

    @action(detail=True, methods=['get'])
    def products(self, request, slug=None):
        """Get products by brand"""
        brand = self.get_object()
        products = Product.objects.filter(brand=brand, status='active').order_by('-created_at')
        serializer = ProductListSerializer(products, many=True)
        return Response(serializer.data)


class ReviewViewSet(viewsets.ModelViewSet):
    """Review CRUD operations"""
    queryset = Review.objects.filter(is_approved=True)
    serializer_class = ReviewSerializer

    def get_queryset(self):
        queryset = Review.objects.all()
        product_id = self.request.query_params.get('product')
        if product_id:
            queryset = queryset.filter(product_id=product_id)
        customer_id = self.request.query_params.get('customer_id')
        if customer_id:
            queryset = queryset.filter(customer_id=customer_id)
        return queryset.filter(is_approved=True).order_by('-created_at')

    def perform_create(self, serializer):
        review = serializer.save()
        # Update product rating
        self._update_product_rating(review.product)

    def perform_update(self, serializer):
        review = serializer.save()
        self._update_product_rating(review.product)

    def perform_destroy(self, instance):
        product = instance.product
        instance.delete()
        self._update_product_rating(product)

    def _update_product_rating(self, product):
        """Recalculate product average rating"""
        stats = Review.objects.filter(product=product, is_approved=True).aggregate(
            avg_rating=Avg('rating'),
            count=models.Count('id')
        )
        product.rating_avg = stats['avg_rating'] or 0
        product.rating_count = stats['count'] or 0
        product.save(update_fields=['rating_avg', 'rating_count'])

    @action(detail=True, methods=['post'])
    def helpful(self, request, pk=None):
        """Mark review as helpful"""
        review = self.get_object()
        review.helpful_count += 1
        review.save(update_fields=['helpful_count'])
        return Response({'helpful_count': review.helpful_count})


class WishlistView(APIView):
    """Wishlist operations"""

    def get(self, request, customer_id):
        """Get customer's wishlist"""
        wishlist = Wishlist.objects.filter(customer_id=customer_id).select_related('product')
        serializer = WishlistSerializer(wishlist, many=True)
        return Response(serializer.data)

    def post(self, request):
        """Add product to wishlist"""
        customer_id = request.data.get('customer_id')
        product_id = request.data.get('product_id')
        
        if not customer_id or not product_id:
            return Response(
                {'error': 'customer_id and product_id are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return Response({'error': 'Product not found'}, status=status.HTTP_404_NOT_FOUND)
        
        wishlist_item, created = Wishlist.objects.get_or_create(
            customer_id=customer_id,
            product=product
        )
        
        if created:
            return Response(
                {'message': 'Added to wishlist', 'id': wishlist_item.id},
                status=status.HTTP_201_CREATED
            )
        return Response({'message': 'Already in wishlist', 'id': wishlist_item.id})

    def delete(self, request, customer_id, product_id):
        """Remove product from wishlist"""
        try:
            wishlist_item = Wishlist.objects.get(customer_id=customer_id, product_id=product_id)
            wishlist_item.delete()
            return Response({'message': 'Removed from wishlist'}, status=status.HTTP_204_NO_CONTENT)
        except Wishlist.DoesNotExist:
            return Response({'error': 'Item not found in wishlist'}, status=status.HTTP_404_NOT_FOUND)
