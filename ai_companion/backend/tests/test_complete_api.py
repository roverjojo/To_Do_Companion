import pytest
from rest_framework import status
from api.models import User, Task, DailyPlan, TaskLog
import datetime
from django.utils import timezone

@pytest.mark.django_db
class TestCompleteAPI:
    def test_complete_task(self, client):
        user = User.objects.create_user(email='test@example.com', password='password123')
        from rest_framework_simplejwt.tokens import AccessToken
        access = AccessToken.for_user(user)

        # Create a task
        task = Task.objects.create(user=user, title='Physics', category='study', estimated_time=60)
        
        # Create a daily plan with that task
        today = str(timezone.now().date())
        plan_data = [{"time": "09:00", "task": {"id": str(task.id), "title": task.title, "estimated_time": 60, "status": "pending"}}]
        plan = DailyPlan.objects.create(user=user, date=today, plan=plan_data)

        url = f'/api/tasks/{task.id}/complete/'
        response = client.post(url, HTTP_AUTHORIZATION=f'Bearer {str(access)}')

        assert response.status_code == status.HTTP_200_OK
        task.refresh_from_db()
        assert task.status == 'completed'
        
        # Check task log was created
        assert TaskLog.objects.filter(task=task).exists()
