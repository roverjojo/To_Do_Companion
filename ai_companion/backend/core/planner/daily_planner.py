from .time_utils import add_minutes

def build_schedule(tasks, start_time="09:00"):
    schedule = []
    cursor = start_time
    prev_was_break = False
    
    for i, task in enumerate(tasks):
        # Meal anchoring rule
        if task.get("category") == "meal":
            if cursor < "12:00":
                cursor = "12:00"
            # It will just be placed immediately if between 12 and 14 or after 14 anyway

        # Break rule logic (lookahead)
        insert_break_next = False
        if task.get("category") == "study" and not prev_was_break:
            if i + 1 < len(tasks) and tasks[i+1].get("category") == "study":
                insert_break_next = True

        task_id = task.get("id", task.get("title")) # handle dicts with ids or titles (for tests)
        schedule.append({"time": cursor, "task_id": task_id})
        
        cursor = add_minutes(cursor, task.get("estimated_time", 60))
        prev_was_break = False
        
        if insert_break_next:
            schedule.append({"time": cursor, "task_id": "break"})
            cursor = add_minutes(cursor, 15)
            prev_was_break = True
            
    return schedule
