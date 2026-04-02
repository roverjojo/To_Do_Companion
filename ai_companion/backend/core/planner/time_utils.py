from datetime import datetime, timedelta

def add_minutes(time_str: str, minutes: int) -> str:
    """Add minutes to 'HH:MM' string. Returns 'HH:MM'."""
    t = datetime.strptime(time_str, "%H:%M")
    t = t + timedelta(minutes=minutes)
    return t.strftime("%H:%M")

def diff_minutes(time1: str, time2: str) -> int:
    """Return signed minute difference: time2 - time1. Both 'HH:MM'."""
    t1 = datetime.strptime(time1, "%H:%M")
    t2 = datetime.strptime(time2, "%H:%M")
    diff = (t2 - t1).total_seconds() / 60
    return int(diff)

def shift_plan(plan: list, from_index: int, delay: int) -> list:
    """Shift all plan slots at from_index and beyond by delay minutes. Mutates and returns plan."""
    for i in range(from_index, len(plan)):
        plan[i]["time"] = add_minutes(plan[i]["time"], delay)
    return plan
