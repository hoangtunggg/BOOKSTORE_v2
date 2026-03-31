from rest_framework import serializers
from .models import Staff

class StaffSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source='get_role_display', read_only=True)

    class Meta:
        model = Staff
        fields = ['id', 'name', 'email', 'phone', 'role', 'role_display', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']

class StaffCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = Staff
        fields = ['id', 'name', 'email', 'password', 'phone', 'role']

class StaffLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField()
