from rest_framework import serializers
from .models import Task, DailyPlan, TaskLog

class TaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = ['id', 'title', 'category', 'estimated_time', 'status', 'completed_at', 'created_at']

class DailyPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = DailyPlan
        fields = ['id', 'date', 'plan', 'created_at']

class TaskLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaskLog
        fields = '__all__'
