import jwt
from datetime import datetime, timedelta, timezone
from django.conf import settings
from django.contrib.auth.hashers import make_password, check_password
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import AuthUser
from .serializers import RegisterSerializer, LoginSerializer, TokenValidateSerializer, AuthUserSerializer


def _issue_token(user):
    """Generate JWT token for user"""
    now = datetime.now(timezone.utc)
    roles = [user.role] if user.role else []
    payload = {
        'sub': str(user.id),
        'email': user.email,
        'roles': roles,
        'role': user.role,
        'iat': int(now.timestamp()),
        'exp': int((now + timedelta(minutes=settings.JWT_ACCESS_MINUTES)).timestamp()),
        'iss': settings.JWT_ISSUER,
        'aud': settings.JWT_AUDIENCE,
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


class RegisterView(APIView):
    """Register a new user"""

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data['email']
        password = serializer.validated_data['password']
        role = serializer.validated_data.get('role', 'customer')

        if AuthUser.objects.filter(email=email).exists():
            return Response({'error': 'Email already registered'}, status=status.HTTP_400_BAD_REQUEST)

        user = AuthUser.objects.create(
            email=email,
            password=make_password(password),
            role=role
        )

        token = _issue_token(user)
        return Response({
            'message': 'Registration successful',
            'user': AuthUserSerializer(user).data,
            'token': token
        }, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """Login and get JWT token"""

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data['email']
        password = serializer.validated_data['password']

        try:
            user = AuthUser.objects.get(email=email)
        except AuthUser.DoesNotExist:
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)

        if not user.is_active:
            return Response({'error': 'Account is disabled'}, status=status.HTTP_401_UNAUTHORIZED)

        if not check_password(password, user.password):
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)

        token = _issue_token(user)
        return Response({
            'message': 'Login successful',
            'user': AuthUserSerializer(user).data,
            'token': token
        })


class ValidateTokenView(APIView):
    """Validate JWT token"""

    def post(self, request):
        token = request.data.get('token')
        if not token:
            auth_header = request.headers.get('Authorization', '')
            if auth_header.startswith('Bearer '):
                token = auth_header[7:]

        if not token:
            return Response({'valid': False, 'error': 'No token provided'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            payload = jwt.decode(
                token,
                settings.JWT_SECRET,
                algorithms=[settings.JWT_ALGORITHM],
                audience=settings.JWT_AUDIENCE,
                issuer=settings.JWT_ISSUER
            )
            return Response({'valid': True, 'claims': payload})
        except jwt.ExpiredSignatureError:
            return Response({'valid': False, 'error': 'Token expired'}, status=status.HTTP_401_UNAUTHORIZED)
        except jwt.InvalidTokenError as e:
            return Response({'valid': False, 'error': str(e)}, status=status.HTTP_401_UNAUTHORIZED)
