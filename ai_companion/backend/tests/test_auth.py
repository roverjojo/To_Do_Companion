import pytest
from django.urls import reverse
from rest_framework import status
from api.models import User

@pytest.mark.django_db
class TestAuth:
    def test_register_success(self, client):
        url = '/api/auth/register/'
        data = {'email': 'test@example.com', 'password': 'password123'}
        response = client.post(url, data)
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['data']['user']['email'] == 'test@example.com'
        assert 'access' in response.data['data']
        assert 'refresh' in response.data['data']

    def test_register_duplicate_email(self, client):
        User.objects.create_user(email='test@example.com', password='password123')
        url = '/api/auth/register/'
        data = {'email': 'test@example.com', 'password': 'password123'}
        response = client.post(url, data)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'error' in response.data
        assert response.data['data'] is None

    def test_login_success(self, client):
        User.objects.create_user(email='test@example.com', password='password123')
        url = '/api/auth/login/'
        data = {'email': 'test@example.com', 'password': 'password123'}
        response = client.post(url, data)
        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data['data']
        assert 'refresh' in response.data['data']

    def test_login_wrong_password(self, client):
        User.objects.create_user(email='test@example.com', password='password123')
        url = '/api/auth/login/'
        data = {'email': 'test@example.com', 'password': 'wrongpassword'}
        response = client.post(url, data)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert 'error' in response.data

    def test_refresh_token(self, client):
        user = User.objects.create_user(email='test@example.com', password='password123')
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(user)

        url = '/api/auth/refresh/'
        data = {'refresh': str(refresh)}
        response = client.post(url, data)
        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data['data']

    def test_me_endpoint_with_token(self, client):
        user = User.objects.create_user(email='test@example.com', password='password123')
        from rest_framework_simplejwt.tokens import AccessToken
        access = AccessToken.for_user(user)

        url = '/api/auth/me/'
        response = client.get(url, HTTP_AUTHORIZATION=f'Bearer {str(access)}')
        assert response.status_code == status.HTTP_200_OK
        assert response.data['data']['email'] == 'test@example.com'

    def test_me_endpoint_without_token(self, client):
        url = '/api/auth/me/'
        response = client.get(url)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
