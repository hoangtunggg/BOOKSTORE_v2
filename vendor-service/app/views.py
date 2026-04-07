from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone
from django.db.models import Q
from .models import Vendor, VendorFollower, VendorBankAccount
from .serializers import (
    VendorSerializer, VendorListSerializer, VendorCreateSerializer,
    VendorBankAccountSerializer, VendorFollowerSerializer
)


class VendorListCreate(APIView):
    """List all active vendors or create a new vendor"""

    def get(self, request):
        vendors = Vendor.objects.filter(status='active')

        # Filtering
        q = request.query_params.get('q')
        if q:
            vendors = vendors.filter(
                Q(shop_name__icontains=q) | Q(description__icontains=q)
            )

        city = request.query_params.get('city')
        if city:
            vendors = vendors.filter(city__iexact=city)

        is_verified = request.query_params.get('is_verified')
        if is_verified == 'true':
            vendors = vendors.filter(is_verified=True)
        elif is_verified == 'false':
            vendors = vendors.filter(is_verified=False)

        serializer = VendorListSerializer(vendors, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = VendorCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        vendor = Vendor.objects.create(**serializer.validated_data)
        return Response(VendorSerializer(vendor).data, status=status.HTTP_201_CREATED)


class VendorDetail(APIView):
    """Get or update a vendor"""

    def get(self, request, pk):
        try:
            vendor = Vendor.objects.get(pk=pk)
        except Vendor.DoesNotExist:
            return Response({'error': 'Vendor not found'}, status=status.HTTP_404_NOT_FOUND)

        serializer = VendorSerializer(vendor)
        return Response(serializer.data)

    def patch(self, request, pk):
        try:
            vendor = Vendor.objects.get(pk=pk)
        except Vendor.DoesNotExist:
            return Response({'error': 'Vendor not found'}, status=status.HTTP_404_NOT_FOUND)

        data = request.data
        updatable_fields = [
            'shop_name', 'slug', 'description', 'logo_url', 'banner_url',
            'phone', 'email', 'address', 'city', 'business_license', 'tax_code'
        ]
        for field in updatable_fields:
            if field in data:
                setattr(vendor, field, data[field])

        vendor.save()
        return Response(VendorSerializer(vendor).data)


class VendorByUser(APIView):
    """Get vendor by user ID"""

    def get(self, request, user_id):
        try:
            vendor = Vendor.objects.get(user_id=user_id)
        except Vendor.DoesNotExist:
            return Response({'error': 'Vendor not found'}, status=status.HTTP_404_NOT_FOUND)

        serializer = VendorSerializer(vendor)
        return Response(serializer.data)


class VendorVerify(APIView):
    """Admin verify vendor"""

    def post(self, request, pk):
        try:
            vendor = Vendor.objects.get(pk=pk)
        except Vendor.DoesNotExist:
            return Response({'error': 'Vendor not found'}, status=status.HTTP_404_NOT_FOUND)

        vendor.is_verified = True
        vendor.verified_at = timezone.now()
        vendor.save()
        return Response({'message': 'Vendor verified', 'vendor': VendorSerializer(vendor).data})


class VendorSuspend(APIView):
    """Admin suspend vendor"""

    def post(self, request, pk):
        try:
            vendor = Vendor.objects.get(pk=pk)
        except Vendor.DoesNotExist:
            return Response({'error': 'Vendor not found'}, status=status.HTTP_404_NOT_FOUND)

        vendor.status = 'suspended'
        vendor.save()
        return Response({'message': 'Vendor suspended', 'vendor': VendorSerializer(vendor).data})


class VendorActivate(APIView):
    """Admin activate vendor"""

    def post(self, request, pk):
        try:
            vendor = Vendor.objects.get(pk=pk)
        except Vendor.DoesNotExist:
            return Response({'error': 'Vendor not found'}, status=status.HTTP_404_NOT_FOUND)

        vendor.status = 'active'
        vendor.save()
        return Response({'message': 'Vendor activated', 'vendor': VendorSerializer(vendor).data})


class VendorIncrementSales(APIView):
    """Increment sales count"""

    def post(self, request, pk):
        try:
            vendor = Vendor.objects.get(pk=pk)
        except Vendor.DoesNotExist:
            return Response({'error': 'Vendor not found'}, status=status.HTTP_404_NOT_FOUND)

        quantity = request.data.get('quantity', 1)
        revenue = request.data.get('revenue', 0)

        vendor.total_sales += quantity
        vendor.total_revenue += revenue
        vendor.save()
        return Response({
            'message': 'Sales incremented',
            'total_sales': vendor.total_sales,
            'total_revenue': str(vendor.total_revenue)
        })


class VendorUpdateRating(APIView):
    """Update rating from review service"""

    def post(self, request, pk):
        try:
            vendor = Vendor.objects.get(pk=pk)
        except Vendor.DoesNotExist:
            return Response({'error': 'Vendor not found'}, status=status.HTTP_404_NOT_FOUND)

        rating_avg = request.data.get('rating_avg')
        rating_count = request.data.get('rating_count')

        if rating_avg is not None:
            vendor.rating_avg = rating_avg
        if rating_count is not None:
            vendor.rating_count = rating_count

        vendor.save()
        return Response({
            'message': 'Rating updated',
            'rating_avg': str(vendor.rating_avg),
            'rating_count': vendor.rating_count
        })


class VendorStats(APIView):
    """Get vendor statistics"""

    def get(self, request, pk):
        try:
            vendor = Vendor.objects.get(pk=pk)
        except Vendor.DoesNotExist:
            return Response({'error': 'Vendor not found'}, status=status.HTTP_404_NOT_FOUND)

        return Response({
            'vendor_id': vendor.id,
            'shop_name': vendor.shop_name,
            'rating_avg': str(vendor.rating_avg),
            'rating_count': vendor.rating_count,
            'total_products': vendor.total_products,
            'total_sales': vendor.total_sales,
            'total_revenue': str(vendor.total_revenue),
            'follower_count': vendor.follower_count,
            'is_verified': vendor.is_verified,
            'status': vendor.status
        })


class VendorFollow(APIView):
    """Follow a vendor"""

    def post(self, request, pk):
        try:
            vendor = Vendor.objects.get(pk=pk)
        except Vendor.DoesNotExist:
            return Response({'error': 'Vendor not found'}, status=status.HTTP_404_NOT_FOUND)

        customer_id = request.data.get('customer_id')
        if not customer_id:
            return Response({'error': 'customer_id is required'}, status=status.HTTP_400_BAD_REQUEST)

        # Check if already following
        if VendorFollower.objects.filter(vendor=vendor, customer_id=customer_id).exists():
            return Response({'error': 'Already following this vendor'}, status=status.HTTP_400_BAD_REQUEST)

        VendorFollower.objects.create(vendor=vendor, customer_id=customer_id)
        vendor.follower_count += 1
        vendor.save()

        return Response({'message': 'Vendor followed', 'follower_count': vendor.follower_count})


class VendorUnfollow(APIView):
    """Unfollow a vendor"""

    def delete(self, request, pk):
        try:
            vendor = Vendor.objects.get(pk=pk)
        except Vendor.DoesNotExist:
            return Response({'error': 'Vendor not found'}, status=status.HTTP_404_NOT_FOUND)

        customer_id = request.data.get('customer_id')
        if not customer_id:
            return Response({'error': 'customer_id is required'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            follower = VendorFollower.objects.get(vendor=vendor, customer_id=customer_id)
        except VendorFollower.DoesNotExist:
            return Response({'error': 'Not following this vendor'}, status=status.HTTP_400_BAD_REQUEST)

        follower.delete()
        vendor.follower_count = max(0, vendor.follower_count - 1)
        vendor.save()

        return Response({'message': 'Vendor unfollowed', 'follower_count': vendor.follower_count})


class VendorFollowers(APIView):
    """List vendor followers"""

    def get(self, request, pk):
        try:
            vendor = Vendor.objects.get(pk=pk)
        except Vendor.DoesNotExist:
            return Response({'error': 'Vendor not found'}, status=status.HTTP_404_NOT_FOUND)

        followers = VendorFollower.objects.filter(vendor=vendor)
        serializer = VendorFollowerSerializer(followers, many=True)
        return Response(serializer.data)


class VendorsFollowedByCustomer(APIView):
    """Get vendors followed by a customer"""

    def get(self, request, customer_id):
        following = VendorFollower.objects.filter(customer_id=customer_id)
        vendor_ids = following.values_list('vendor_id', flat=True)
        vendors = Vendor.objects.filter(id__in=vendor_ids)
        serializer = VendorListSerializer(vendors, many=True)
        return Response(serializer.data)


class VendorBankAccountList(APIView):
    """List and add bank accounts for a vendor"""

    def get(self, request, pk):
        try:
            vendor = Vendor.objects.get(pk=pk)
        except Vendor.DoesNotExist:
            return Response({'error': 'Vendor not found'}, status=status.HTTP_404_NOT_FOUND)

        accounts = VendorBankAccount.objects.filter(vendor=vendor)
        serializer = VendorBankAccountSerializer(accounts, many=True)
        return Response(serializer.data)

    def post(self, request, pk):
        try:
            vendor = Vendor.objects.get(pk=pk)
        except Vendor.DoesNotExist:
            return Response({'error': 'Vendor not found'}, status=status.HTTP_404_NOT_FOUND)

        data = request.data.copy()
        data['vendor'] = vendor.id

        serializer = VendorBankAccountSerializer(data=data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        # If this is the first account or is_primary is True, make it primary
        is_primary = data.get('is_primary', False)
        if not VendorBankAccount.objects.filter(vendor=vendor).exists():
            is_primary = True

        if is_primary:
            VendorBankAccount.objects.filter(vendor=vendor).update(is_primary=False)

        account = VendorBankAccount.objects.create(
            vendor=vendor,
            bank_name=serializer.validated_data['bank_name'],
            account_number=serializer.validated_data['account_number'],
            account_holder=serializer.validated_data['account_holder'],
            branch=serializer.validated_data.get('branch', ''),
            is_primary=is_primary
        )

        return Response(VendorBankAccountSerializer(account).data, status=status.HTTP_201_CREATED)


class BankAccountDelete(APIView):
    """Delete a bank account"""

    def delete(self, request, pk):
        try:
            account = VendorBankAccount.objects.get(pk=pk)
        except VendorBankAccount.DoesNotExist:
            return Response({'error': 'Bank account not found'}, status=status.HTTP_404_NOT_FOUND)

        account.delete()
        return Response({'message': 'Bank account deleted'}, status=status.HTTP_204_NO_CONTENT)


class BankAccountSetPrimary(APIView):
    """Set bank account as primary"""

    def patch(self, request, pk):
        try:
            account = VendorBankAccount.objects.get(pk=pk)
        except VendorBankAccount.DoesNotExist:
            return Response({'error': 'Bank account not found'}, status=status.HTTP_404_NOT_FOUND)

        # Reset all other accounts for this vendor
        VendorBankAccount.objects.filter(vendor=account.vendor).update(is_primary=False)

        account.is_primary = True
        account.save()

        return Response({'message': 'Bank account set as primary', 'account': VendorBankAccountSerializer(account).data})
