from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import register_user, login_user, get_me
import json
from rest_framework.response import Response

class CustomTokenRefreshView(TokenRefreshView):
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200:
            return Response({
                'data': {
                    'access': response.data.get('access')
                },
                'error': None
            })
        return Response({'data': None, 'error': 'Invalid refresh token'}, status=response.status_code)

urlpatterns = [
    path('register/', register_user, name='register'),
    path('login/', login_user, name='login'),
    path('refresh/', CustomTokenRefreshView.as_view(), name='token_refresh'),
    path('me/', get_me, name='me'),
]
