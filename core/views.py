from django.contrib import messages
from django.shortcuts import redirect, render
from django.utils import timezone
from exams.models import Exam, ExamTask
from interests.models import InterestItem
from projects.models import Project, ProjectModule
from .forms import SiteSettingForm
from .models import SiteSetting

def dashboard(request):
    today = timezone.localdate()
    active_projects = Project.objects.filter(is_archived=False).prefetch_related("modules").order_by("-updated_at")
    active_exams = Exam.objects.filter(is_archived=False).prefetch_related("tasks").order_by("exam_date")
    exams = active_exams[:4]
    active_project_modules = ProjectModule.objects.filter(is_active=True, status="in_progress").select_related("project")[:8]
    active_exam_modules = ExamTask.objects.filter(is_active=True, status="in_progress").select_related("exam")[:8]
    return render(request, "core/dashboard.html", {
        "today": today,
        "exams": exams,
        "projects": active_projects[:4],
        "active_project_modules": active_project_modules,
        "active_exam_modules": active_exam_modules,
        "recent_interests": InterestItem.objects.filter(is_archived=False).prefetch_related("tags").order_by("-updated_at")[:6],
        "project_count": active_projects.count(),
        "exam_count": active_exams.count(),
        "active_count": active_project_modules.count() + active_exam_modules.count(),
        "interest_count": InterestItem.objects.filter(is_archived=False).count(),
    })

def settings_view(request):
    setting = SiteSetting.load()
    form = SiteSettingForm(request.POST or None, instance=setting)
    if request.method == "POST" and form.is_valid():
        form.save(); messages.success(request, "设置已保存"); return redirect("settings")
    return render(request, "core/settings.html", {"form": form})
