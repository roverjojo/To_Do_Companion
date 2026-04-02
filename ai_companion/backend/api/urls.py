from django.urls import path
from .views import create_plan, complete_task, review_today, chat

urlpatterns = [
    path('create_plan/', create_plan, name='create_plan'),
    path('tasks/<uuid:task_id>/complete/', complete_task, name='complete_task'),
    path('review/today/', review_today, name='review_today'),
    path('chat/', chat, name='chat'),
]

