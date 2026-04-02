import pytest
from rest_framework import status
from api.models import User, Task, DailyPlan, TaskLog
from django.utils import timezone

@pytest.mark.django_db
class TestIntegration:
    def test_full_flow(self, client):
        # 1. Register
        reg_url = '/api/auth/register/'
        reg_data = {'email': 'integration@example.com', 'password': 'password123'}
        reg_res = client.post(reg_url, reg_data)
        assert reg_res.status_code == status.HTTP_201_CREATED, f"Register failed: {reg_res.data}"
        access = reg_res.data['data']['access']
        
        # 2. POST /api/create_plan
        plan_url = '/api/create_plan/'
        plan_data = {'text': 'physics and maths then rest'}
        plan_res = client.post(plan_url, plan_data, HTTP_AUTHORIZATION=f'Bearer {access}')
        
        assert plan_res.status_code == status.HTTP_200_OK, f"Plan failed: {plan_res.data}"
        schedule = plan_res.data['data']['schedule']
        assert len(schedule) >= 3
        
        first_task_id = schedule[0]['task']['id']
        
        # 4. POST /api/tasks/<first_task_id>/complete
        complete_url = f'/api/tasks/{first_task_id}/complete/'
        comp_res = client.post(complete_url, HTTP_AUTHORIZATION=f'Bearer {access}')
        
        assert comp_res.status_code == status.HTTP_200_OK, f"Complete failed: {comp_res.data}"
        
        # 5. Assert: TaskLog created
        assert TaskLog.objects.filter(task_id=first_task_id).exists()
        
        # 7. GET /api/review/today
        review_url = '/api/review/today/'
        rev_res = client.get(review_url, HTTP_AUTHORIZATION=f'Bearer {access}')
        
        assert rev_res.status_code == status.HTTP_200_OK, f"Review failed: {rev_res.data}"
        data = rev_res.data['data']
        assert data['completed'] == 1
        assert data['pending'] >= 1
        assert len(data['insight']) > 0
