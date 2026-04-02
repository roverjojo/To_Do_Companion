import pytest
from core.trainer.trainer import queue_update, get_user_patterns
from api.models import User, KeywordWeights, Task, TaskLog

@pytest.mark.django_db
class TestTrainer:
    def test_queue_update_creates_new_keyword(self):
        user = User.objects.create_user(email='test@example.com', password='password123')
        assert KeywordWeights.objects.count() == 0
        
        queue_update(str(user.id), "coding", 90)
        
        kw = KeywordWeights.objects.first()
        assert kw is not None
        assert kw.keyword == "coding"
        assert kw.estimated_time == 90
        assert kw.confidence == 0.5
        
    def test_queue_update_modifies_existing_keyword(self):
        user = User.objects.create_user(email='test@example.com', password='password123')
        KeywordWeights.objects.create(user=user, keyword="coding", category="study", estimated_time=60, confidence=0.5)
        
        # Suppose task took 90 minutes. New estimate = 60 * 0.7 + 90 * 0.3 = 42 + 27 = 69
        queue_update(str(user.id), "coding", 90)
        
        kw = KeywordWeights.objects.first()
        assert kw.estimated_time == 69
        assert kw.confidence == 0.55
        
    def test_get_user_patterns(self):
        user = User.objects.create_user(email='test@example.com', password='password123')
        patterns = get_user_patterns(str(user.id))
        
        assert isinstance(patterns, dict)
        assert "completion_rate" in patterns
        assert "avg_delay_by_category" in patterns
