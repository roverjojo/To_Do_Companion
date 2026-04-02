import datetime
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response

from .models import Task, DailyPlan, TaskLog
from .serializers import TaskSerializer
from core.nlp.task_parser import parse
from core.planner.daily_planner import build_schedule
from core.planner.time_utils import diff_minutes, shift_plan

# For Phase 9 integration
try:
    from core.trainer.trainer import queue_update, get_user_patterns
except ImportError:
    def queue_update(*args, **kwargs): pass
    def get_user_patterns(*args, **kwargs): return {}

@api_view(['POST'])
@permission_classes([AllowAny])
def create_plan(request):
    text = request.data.get('text', '')
    date_str = request.data.get('date', str(datetime.date.today()))
    start_time = request.data.get('start_time', '09:00')

    user = request.user if request.user.is_authenticated else None
    
    # Pre-process patterns if Phase 10 enabled
    patterns = get_user_patterns(str(user.id)) if user else {}
    
    # 1. Parse
    task_list = parse(text, user.id if user else None, patterns)
    
    created_tasks = []
    if user:
        # 2. Bulk Create
        for t in task_list:
            created_tasks.append(
                Task(
                    user=user,
                    title=t['title'],
                    category=t['category'],
                    estimated_time=t['estimated_time']
                )
            )
        Task.objects.bulk_create(created_tasks)
        # Fetch the newly created ones to get their IDs
        created_tasks = list(Task.objects.filter(user=user).order_by('-created_at')[:len(created_tasks)][::-1])
    else:
        # Guest mode
        for idx, t in enumerate(task_list):
            t['id'] = f"guest-task-{idx}"
            created_tasks.append(t)

    # 3. Schedule
    # Format for planner: needs a dict or object with id, category, estimated_time
    # Let's map to dict
    schedulable_tasks = []
    for ct in created_tasks:
        if isinstance(ct, Task):
            schedulable_tasks.append({
                "id": str(ct.id),
                "title": ct.title,
                "category": ct.category,
                "estimated_time": ct.estimated_time
            })
        else:
            schedulable_tasks.append(ct)
            
    schedule = build_schedule(schedulable_tasks, start_time)
    
    # Hydrate task details into schedule
    task_map = {str(t["id"]): t for t in schedulable_tasks}
    hydrated_schedule = []
    for slot in schedule:
        tid = slot["task_id"]
        if tid == "break":
            hydrated_schedule.append({
                "time": slot["time"],
                "task": {"id": "break", "title": "Break", "category": "break", "estimated_time": 15, "status": "pending"}
            })
        else:
            tdata = task_map[tid]
            tdata["status"] = "pending"
            hydrated_schedule.append({
                "time": slot["time"],
                "task": tdata
            })

    # 4. Save Plan
    plan_id = "guest-plan"
    if user:
        # Check if plan for today already exists, if so update or recreate
        DailyPlan.objects.filter(user=user, date=date_str).delete()
        new_plan = DailyPlan.objects.create(
            user=user,
            date=date_str,
            plan=hydrated_schedule
        )
        plan_id = str(new_plan.id)

    # 5. Return
    return Response({
        "data": {
            "plan_id": plan_id,
            "date": date_str,
            "schedule": hydrated_schedule
        },
        "error": None
    }, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def complete_task(request, task_id):
    try:
        task = Task.objects.get(id=task_id, user=request.user)
    except Task.DoesNotExist:
        return Response({"data": None, "error": "Task not found"}, status=status.HTTP_404_NOT_FOUND)

    # 2. Complete
    task.status = "completed"
    task.completed_at = timezone.now()
    task.save()

    # 3. Find plan
    today = str(timezone.now().date())
    plan_obj = DailyPlan.objects.filter(user=request.user, date=today).first()
    
    delay_minutes = 0
    updated_schedule = []

    if plan_obj:
        plan_data = plan_obj.plan
        current_index = -1
        planned_time = "00:00"
        
        for i, slot in enumerate(plan_data):
            if slot["task"].get("id") == str(task_id):
                current_index = i
                planned_time = slot["time"]
                slot["task"]["status"] = "completed"
                break
                
        actual_time_str = task.completed_at.strftime("%H:%M")
        
        # 4. delay = diff_minutes
        delay = diff_minutes(planned_time, actual_time_str)
        if delay < 0: delay = 0 # Don't shift backward if early
        delay_minutes = delay
        
        # 5. shift_plan
        if delay > 0 and current_index != -1:
            shifted_subplan = shift_plan(plan_data, current_index + 1, delay)
            plan_data = plan_data[:current_index + 1] + shifted_subplan[current_index + 1:]
            
        # 6. Save updated plan
        plan_obj.plan = plan_data
        plan_obj.save()
        updated_schedule = plan_data
        
        # 7. Create TaskLog
        TaskLog.objects.create(
            task=task,
            planned_time=datetime.datetime.strptime(planned_time, "%H:%M").time(),
            actual_time=task.completed_at,
            delay_minutes=delay_minutes
        )

        # 8. Trainer
        if delay_minutes > 15:
            import threading
            threading.Thread(target=queue_update, args=(str(request.user.id), task.title, task.estimated_time + delay_minutes)).start()

    return Response({
        "data": {
            "task": TaskSerializer(task).data,
            "updated_schedule": updated_schedule,
            "delay_minutes": delay_minutes
        },
        "error": None
    })

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def review_today(request):
    today = str(timezone.now().date())
    plan_obj = DailyPlan.objects.filter(user=request.user, date=today).first()
    
    if not plan_obj:
        return Response({"data": None, "error": "No daily plan found"}, status=status.HTTP_404_NOT_FOUND)
        
    tasks = Task.objects.filter(user=request.user, created_at__date=timezone.now().date())
    completed = tasks.filter(status="completed").count()
    pending = tasks.filter(status="pending").count()
    skipped = tasks.filter(status="skipped").count()
    
    task_logs = TaskLog.objects.filter(task__in=tasks)
    
    total_planned = sum(t.estimated_time for t in tasks)
    total_actual = total_planned + sum(l.delay_minutes for l in task_logs if l.delay_minutes > 0)
    
    avg_delay = 0
    if task_logs.exists():
        avg_delay = sum(l.delay_minutes for l in task_logs) // task_logs.count()
        
    # Phase 7 Insight Generation goes here
    insight = "Great work!"
    try:
        from core.llm.chat import generate_review_insight
        insight = generate_review_insight(str(request.user.id), {
            "completed": completed,
            "pending": pending,
            "skipped": skipped,
            "total_planned": total_planned,
            "total_actual": total_actual,
            "avg_delay": avg_delay
        })
    except ImportError:
        pass
        
    return Response({
        "data": {
            "date": today,
            "completed": completed,
            "pending": pending,
            "skipped": skipped,
            "total_planned_minutes": total_planned,
            "total_actual_minutes": total_actual,
            "avg_delay_minutes": avg_delay,
            "insight": insight
        },
        "error": None
    })

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def chat(request):
    message = request.data.get('message', '')
    if not message:
        return Response({"data": None, "error": "Message is required"}, status=status.HTTP_400_BAD_REQUEST)
        
    # Super basic intent routing for demonstration
    intent = "free"
    message_lower = message.lower()
    if "plan" in message_lower and "nahi" in message_lower or "thak" in message_lower:
        intent = "override"
    elif "review" in message_lower or "stats" in message_lower:
        intent = "review"
    elif "schedule" in message_lower or "create" in message_lower:
        intent = "planning"
        
    try:
        from core.llm.chat import chat_companion
        reply = chat_companion(str(request.user.id), message, intent)
    except ImportError:
        reply = "I'm offline right now."
        
    return Response({
        "data": {
            "reply": reply,
            "suggested_action": "modify_plan" if intent == "override" else "none",
            "intent": intent
        },
        "error": None
    })
