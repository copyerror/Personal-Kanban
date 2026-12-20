from django.utils import timezone
from .models import ProjectModule

def soft_delete(module):
    module.is_active = False; module.deleted_at = timezone.now(); module.save(update_fields=["is_active", "deleted_at", "updated_at"])

def derived_task_status(task, today=None):
    if task.status == "completed":
        return "completed"
    if not task.start_date or not task.end_date:
        return task.status
    today = today or timezone.localdate()
    effective_end = task.forecast_end_date or task.end_date
    if today < task.start_date:
        return "not_started"
    if today > effective_end:
        return "blocked"
    return "in_progress"

def sync_task_schedule(task, today=None, record_completion=False):
    today = today or timezone.localdate()
    changed = []
    if task.status == "completed":
        if record_completion and not task.completed_at:
            task.completed_at = today
            changed.append("completed_at")
    else:
        if task.completed_at:
            task.completed_at = None
            changed.append("completed_at")
        status = derived_task_status(task, today)
        if status != task.status:
            task.status = status
            changed.append("status")
    if changed:
        task.save(update_fields=[*changed, "updated_at"])
    return task

def mark_overdue_tasks(project=None):
    tasks = ProjectModule.objects.filter(is_active=True)
    if project is not None:
        tasks = tasks.filter(project=project)
    today = timezone.localdate()
    changed = 0
    for task in tasks:
        before = (task.status, task.completed_at)
        sync_task_schedule(task, today)
        changed += before != (task.status, task.completed_at)
    return changed
