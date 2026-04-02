import pytest
from core.planner.daily_planner import build_schedule
from core.planner.time_utils import add_minutes, diff_minutes, shift_plan

def test_add_minutes():
    assert add_minutes("09:00", 60) == "10:00"
    assert add_minutes("09:45", 30) == "10:15"

def test_diff_minutes():
    assert diff_minutes("09:00", "09:30") == 30
    assert diff_minutes("10:00", "09:30") == -30

def test_shift_plan():
    plan = [{"time": "09:00"}, {"time": "10:00"}]
    shifted = shift_plan(plan, 1, 30)
    assert shifted[1]["time"] == "10:30"
    assert shifted[0]["time"] == "09:00"

def test_build_schedule_auto_break():
    tasks = [
        {"id": "t1", "category": "study", "estimated_time": 60},
        {"id": "t2", "category": "study", "estimated_time": 60}
    ]
    schedule = build_schedule(tasks)
    assert len(schedule) == 3
    assert schedule[0]["task_id"] == "t1"
    assert schedule[1]["task_id"] == "break"
    assert schedule[1]["time"] == "10:00"
    assert schedule[2]["task_id"] == "t2"
    assert schedule[2]["time"] == "10:15"

def test_build_schedule_no_break():
    tasks = [
        {"id": "t1", "category": "exercise", "estimated_time": 45},
        {"id": "t2", "category": "meal", "estimated_time": 30}
    ]
    schedule = build_schedule(tasks)
    assert len(schedule) == 2
    assert schedule[0]["task_id"] == "t1"
    assert schedule[1]["task_id"] == "t2"
    assert schedule[1]["time"] == "12:00" # Due to meal anchoring logic!
    
def test_build_schedule_meal_anchoring():
    tasks = [
        {"id": "t1", "category": "study", "estimated_time": 60},
        {"id": "t2", "category": "meal", "estimated_time": 30}
    ]
    schedule = build_schedule(tasks, "14:00")
    assert len(schedule) == 2
    assert schedule[0]["time"] == "14:00"
    assert schedule[1]["time"] == "15:00" 
    # Because 15:00 is not < 12:00, it shouldn't get pushed to 12.
