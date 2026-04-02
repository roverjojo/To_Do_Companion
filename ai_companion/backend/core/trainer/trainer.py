from api.models import TaskLog, KeywordWeights, User, Task
from django.db.models import Avg, F, ExpressionWrapper, Sum, Count
from django.db.models.fields import IntegerField

def queue_update(user_id: str, keyword: str, actual_minutes: int):
    user = User.objects.get(id=user_id)
    kw = KeywordWeights.objects.filter(user=user, keyword__iexact=keyword).first()
    if kw:
        new_estimate = int(kw.estimated_time * 0.7 + actual_minutes * 0.3)
        kw.estimated_time = new_estimate
        kw.confidence = min(1.0, kw.confidence + 0.05)
        kw.save()
    else:
        # First time user is doing something with this keyword
        # Give it a default mapping
        KeywordWeights.objects.create(
            user=user,
            keyword=keyword,
            category="personal",
            estimated_time=actual_minutes,
            confidence=0.5
        )

def retrain_keyword_weights(user_id: str):
    # This serves as a batch job that could be triggered separately
    pass

def get_user_patterns(user_id: str) -> dict:
    user = User.objects.get(id=user_id)
    
    # 1. Avg delay by category
    tasks = Task.objects.filter(user=user)
    logs = TaskLog.objects.filter(task__in=tasks)
    
    if not logs.exists():
        return {
            "avg_delay_by_category": {},
            "peak_window": "10:00-12:00",
            "completion_rate": 0.0,
            "most_skipped": "none",
            "streak_days": 0
        }
        
    # Calculate avg delay naive
    delay_by_cat = {}
    for cat in [c[0] for c in Task.CATEGORY_CHOICES]:
        cat_logs = logs.filter(task__category=cat)
        if cat_logs.exists():
            avg = cat_logs.aggregate(avg=Avg('delay_minutes'))['avg']
            delay_by_cat[cat] = int(avg) if avg else 0
            
    # Completion rate
    completed = tasks.filter(status='completed').count()
    total = tasks.exclude(status='pending').count() or 1
    completion_rate = round(completed / total, 2)
    
    # Most skipped
    skipped = tasks.filter(status='skipped').values('category').annotate(c=Count('id')).order_by('-c').first()
    most_skipped = skipped['category'] if skipped else "none"
    
    # Simple hardcoded peak window for now, normally would group by hour
    peak_window = "10:00-12:00"
    
    return {
        "avg_delay_by_category": delay_by_cat,
        "peak_window": peak_window,
        "completion_rate": completion_rate,
        "most_skipped": most_skipped,
        "streak_days": 1
    }
