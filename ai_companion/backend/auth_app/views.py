from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView
from django.contrib.auth import authenticate
from api.models import User
from django.core.validators import validate_email
from django.core.exceptions import ValidationError

def get_tokens_for_user(user):
    refresh = RefreshToken.for_user(user)
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }

@api_view(['POST'])
@permission_classes([AllowAny])
def register_user(request):
    email = request.data.get('email')
    password = request.data.get('password')

    if not email or not password:
        return Response({'data': None, 'error': 'Email and password are required'}, status=status.HTTP_400_BAD_REQUEST)

    if len(password) < 8:
        return Response({'data': None, 'error': 'Password must be at least 8 characters'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        validate_email(email)
    except ValidationError:
        return Response({'data': None, 'error': 'Invalid email format'}, status=status.HTTP_400_BAD_REQUEST)

    if User.objects.filter(email=email).exists():
        return Response({'data': None, 'error': 'Email already registered'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        user = User.objects.create_user(email=email, password=password)
        tokens = get_tokens_for_user(user)
        return Response({
            'data': {
                'user': {'id': str(user.id), 'email': user.email, 'role': user.role},
                'access': tokens['access'],
                'refresh': tokens['refresh']
            },
            'error': None
        }, status=status.HTTP_201_CREATED)
    except Exception as e:
        return Response({'data': None, 'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@permission_classes([AllowAny])
def login_user(request):
    email = request.data.get('email')
    password = request.data.get('password')

    if not email or not password:
        return Response({'data': None, 'error': 'Email and password are required'}, status=status.HTTP_400_BAD_REQUEST)

    user = authenticate(email=email, password=password)
    if user is not None:
        tokens = get_tokens_for_user(user)
        return Response({
            'data': {
                'access': tokens['access'],
                'refresh': tokens['refresh']
            },
            'error': None
        }, status=status.HTTP_200_OK)
    else:
        return Response({'data': None, 'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_me(request):
    user = request.user
    return Response({
        'data': {
            'id': str(user.id),
            'email': user.email,
            'role': user.role,
            'created_at': user.created_at
        },
        'error': None
    }, status=status.HTTP_200_OK)
