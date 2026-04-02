from django.contrib import admin
from .models import User, Task, DailyPlan, TaskLog, KeywordWeights

admin.site.register(User)
admin.site.register(Task)
admin.site.register(DailyPlan)
admin.site.register(TaskLog)
admin.site.register(KeywordWeights)
