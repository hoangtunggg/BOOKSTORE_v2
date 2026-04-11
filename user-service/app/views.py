from rest_framework import viewsets
from .models import UserProfile, UserRoleAssignment
from .serializers import UserProfileSerializer, UserRoleAssignmentSerializer

class ProductViewSet(viewsets.ModelViewSet):
    queryset = UserProfile.objects.all().order_by('-created_at')
    serializer_class = UserProfileSerializer

class UserRoleAssignmentViewSet(viewsets.ModelViewSet):
    queryset = UserRoleAssignment.objects.all().order_by('-created_at')
    serializer_class = UserRoleAssignmentSerializer
