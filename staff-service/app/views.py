from django.contrib.auth.hashers import make_password, check_password
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Staff
from .serializers import StaffSerializer, StaffCreateSerializer, StaffLoginSerializer


class StaffListCreate(APIView):
    """List all staff or create a new staff member"""

    def get(self, request):
        staff = Staff.objects.all()
        serializer = StaffSerializer(staff, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = StaffCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data['email']
        if Staff.objects.filter(email=email).exists():
            return Response({'error': 'Email already registered'}, status=status.HTTP_400_BAD_REQUEST)

        staff = Staff.objects.create(
            name=serializer.validated_data['name'],
            email=email,
            password=make_password(serializer.validated_data['password']),
            phone=serializer.validated_data.get('phone', ''),
            role=serializer.validated_data.get('role', 'sales')
        )
        return Response(StaffSerializer(staff).data, status=status.HTTP_201_CREATED)


class StaffDetail(APIView):
    """Get, update or delete a staff member"""

    def get(self, request, pk):
        try:
            staff = Staff.objects.get(pk=pk)
        except Staff.DoesNotExist:
            return Response({'error': 'Staff not found'}, status=status.HTTP_404_NOT_FOUND)

        serializer = StaffSerializer(staff)
        return Response(serializer.data)

    def patch(self, request, pk):
        try:
            staff = Staff.objects.get(pk=pk)
        except Staff.DoesNotExist:
            return Response({'error': 'Staff not found'}, status=status.HTTP_404_NOT_FOUND)

        data = request.data
        if 'name' in data:
            staff.name = data['name']
        if 'phone' in data:
            staff.phone = data['phone']
        if 'role' in data:
            staff.role = data['role']
        if 'is_active' in data:
            staff.is_active = data['is_active']
        if 'password' in data:
            staff.password = make_password(data['password'])

        staff.save()
        return Response(StaffSerializer(staff).data)

    def delete(self, request, pk):
        try:
            staff = Staff.objects.get(pk=pk)
        except Staff.DoesNotExist:
            return Response({'error': 'Staff not found'}, status=status.HTTP_404_NOT_FOUND)

        staff.delete()
        return Response({'message': 'Staff deleted'}, status=status.HTTP_204_NO_CONTENT)


class StaffLogin(APIView):
    """Staff login"""

    def post(self, request):
        serializer = StaffLoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data['email']
        password = serializer.validated_data['password']

        try:
            staff = Staff.objects.get(email=email)
        except Staff.DoesNotExist:
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)

        if not staff.is_active:
            return Response({'error': 'Account is disabled'}, status=status.HTTP_401_UNAUTHORIZED)

        if not check_password(password, staff.password):
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)

        return Response({
            'message': 'Login successful',
            'staff': StaffSerializer(staff).data
        })
