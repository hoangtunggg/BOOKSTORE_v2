import jwt
import requests
from django.conf import settings
from django.http import JsonResponse
from .metrics_store import record_auth


# Public paths that don't require authentication
PUBLIC_PATH_PREFIXES = (
    '/store/',
    '/store/login/',
    '/store/register/',
    '/store/laptops/',
    '/store/mobiles/',
    '/store/laptop/',
    '/store/mobile/',
    '/store/search/',
    '/staff/login/',
    '/health/',
    '/admin/',
)

# Protected paths that require authentication
PROTECTED_PATH_PREFIXES = (
    '/store/profile/',
    '/store/cart/',
    '/store/add-to-cart/',
    '/store/remove-from-cart/',
    '/store/checkout/',
    '/store/orders/',
    '/api/',
)

# Role-based access control
ROLE_REQUIRED_PREFIXES = {
    '/staff/': {'staff', 'admin'},
    '/store/profile/': {'customer', 'admin', 'staff'},
    '/store/cart/': {'customer', 'admin', 'staff'},
    '/store/checkout/': {'customer', 'admin', 'staff'},
    '/store/orders/': {'customer', 'admin', 'staff'},
}


def _is_public_path(path):
    """Check if path is public (no auth required)"""
    # Allow static files and admin
    if path.startswith('/static/') or path.startswith('/admin/'):
        return True

    # Exact match for store home
    if path == '/store/' or path == '/':
        return True

    # Check public prefixes but exclude protected ones
    for prefix in PROTECTED_PATH_PREFIXES:
        if path.startswith(prefix):
            return False

    for prefix in PUBLIC_PATH_PREFIXES:
        if path.startswith(prefix):
            return True

    return False


def _extract_token(request):
    """Extract JWT token from session or Authorization header"""
    # Try session first
    token = request.session.get('jwt_token')
    if token:
        return token

    # Try Authorization header
    auth_header = request.headers.get('Authorization', '')
    if auth_header.startswith('Bearer '):
        return auth_header[7:]

    return None


def _validate_token(token):
    """Validate JWT token and return claims"""
    try:
        # Try to validate with auth-service
        try:
            response = requests.post(
                f"{settings.AUTH_SERVICE_URL}/auth/validate/",
                json={'token': token},
                timeout=2
            )
            if response.status_code == 200:
                data = response.json()
                if data.get('valid'):
                    return data.get('claims')
        except Exception:
            pass

        # Fallback to local validation
        claims = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=['HS256'],
            audience=settings.JWT_AUDIENCE,
            issuer=settings.JWT_ISSUER
        )
        return claims
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def _extract_roles(claims):
    if not claims:
        return set()
    claim_roles = claims.get('roles')
    if isinstance(claim_roles, list):
        return {role for role in claim_roles if role}
    legacy_role = claims.get('role')
    return {legacy_role} if legacy_role else set()


class JWTValidationMiddleware:
    """Middleware for JWT validation and role-based access control"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path

        # Skip public paths
        if _is_public_path(path):
            return self.get_response(request)

        # Extract and validate token
        token = _extract_token(request)
        claims = None
        if token:
            claims = _validate_token(token)

        # Store claims in request for use in views
        request.jwt_claims = claims

        # Check if path requires authentication
        requires_auth = any(path.startswith(prefix) for prefix in PROTECTED_PATH_PREFIXES)
        if requires_auth and not claims:
            record_auth(False)
            # For web routes, redirect to login
            if not path.startswith('/api/'):
                from django.shortcuts import redirect
                return redirect('/store/login/')
            return JsonResponse({'error': 'Unauthorized'}, status=401)

        # Check role-based access
        for prefix, required_roles in ROLE_REQUIRED_PREFIXES.items():
            if path.startswith(prefix):
                user_roles = _extract_roles(claims)
                if user_roles.isdisjoint(required_roles):
                    record_auth(False)
                    if not path.startswith('/api/'):
                        from django.shortcuts import redirect
                        return redirect('/store/login/')
                    return JsonResponse({'error': 'Forbidden'}, status=403)

        if requires_auth and claims:
            record_auth(True)

        return self.get_response(request)
