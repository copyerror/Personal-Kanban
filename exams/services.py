from django.utils import timezone
from .models import ExamTask

def soft_delete(task):
    task.is_active=False
    task.deleted_at=timezone.now()
    task.save(update_fields=["is_active", "deleted_at", "updated_at"])

def mark_overdue_tasks(exam=None):
    tasks=ExamTask.objects.filter(is_active=True,end_date__lt=timezone.localdate()).exclude(status="completed")
    if exam is not None:
        tasks=tasks.filter(exam=exam)
    return tasks.update(status="blocked")
