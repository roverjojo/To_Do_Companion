import pytest
from rest_framework import status
from api.models import User, Task, DailyPlan

@pytest.mark.django_db
class TestPlanAPI:
    def test_create_plan_authenticated(self, client):
        user = User.objects.create_user(email='test@example.com', password='password123')
        from rest_framework_simplejwt.tokens import AccessToken
        access = AccessToken.for_user(user)

        url = '/api/create_plan/'
        data = {'text': 'physics and maths then rest'}
        response = client.post(url, data, HTTP_AUTHORIZATION=f'Bearer {str(access)}')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'schedule' in response.data['data']
        # 3 tasks + 1 break = 4 items
        assert len(response.data['data']['schedule']) >= 3
        
        plan_id = response.data['data']['plan_id']
        assert plan_id is not None
        assert DailyPlan.objects.filter(id=plan_id).exists()
        assert Task.objects.filter(user=user).count() == 3

    def test_create_plan_guest(self, client):
        url = '/api/create_plan/'
        data = {'text': 'gym'}
        response = client.post(url, data)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'schedule' in response.data['data']
        assert len(response.data['data']['schedule']) == 1
        assert response.data['data']['plan_id'] == 'guest-plan'
        assert Task.objects.count() == 0  # no tasks saved for guest
