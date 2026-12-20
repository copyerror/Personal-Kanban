from django.contrib import messages
from django.db import transaction
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from .forms import ExamForm, ExamTaskFormSet
from .models import Exam, ExamTask, ExamType
from .services import mark_overdue_tasks, soft_delete

def exam_list(request):
    mark_overdue_tasks()
    kind, query = request.GET.get("type", "active"), request.GET.get("q", "").strip()
    qs = Exam.objects.all().order_by("-updated_at")
    if kind == "archived": qs = qs.filter(is_archived=True)
    elif kind not in ("active", "all"): qs = qs.filter(exam_type=kind, is_archived=False)
    if query: qs = qs.filter(Q(name__icontains=query) | Q(goal__icontains=query))
    types = list(ExamType.objects.all())
    counts = dict(Exam.objects.filter(is_archived=False).values_list("exam_type").annotate(total=Count("id")))
    totals = dict(Exam.objects.values_list("exam_type").annotate(total=Count("id")))
    for item in types: item.project_count, item.total_project_count = counts.get(item.slug, 0), totals.get(item.slug, 0)
    return render(request, "exams/list.html", {"exams": qs, "kind": kind, "query": query, "exam_types": types, "all_count": Exam.objects.count(), "active_count": Exam.objects.filter(is_archived=False).count(), "archived_count": Exam.objects.filter(is_archived=True).count()})
def exam_form(request, pk=None):
    obj = get_object_or_404(Exam, pk=pk) if pk else None
    if obj: mark_overdue_tasks(obj)
    form = ExamForm(request.POST or None, instance=obj)
    task_formset = ExamTaskFormSet(request.POST or None, instance=obj or Exam(), prefix="tasks", queryset=ExamTask.objects.filter(exam=obj, is_active=True) if obj else ExamTask.objects.none(), exam_form=form)
    if request.method == "POST" and form.is_valid() and task_formset.is_valid():
        with transaction.atomic():
            exam = form.save(); task_formset.instance = exam; task_formset.save(commit=False)
            for deleted in task_formset.deleted_objects: soft_delete(deleted)
            position = 0
            for task_form in task_formset.forms:
                if not task_form.cleaned_data or task_form.cleaned_data.get("DELETE"): continue
                task = task_form.save(commit=False); task.exam = exam; task.position = position; task.is_active = True
                if task.end_date and task.end_date < timezone.localdate() and task.status != "completed": task.status = "blocked"
                task.save(); position += 1
        if request.POST.get("action", "return") == "save":
            if request.headers.get("X-Requested-With") == "XMLHttpRequest": return JsonResponse({"ok": True, "edit_url": reverse("exam_edit", args=[exam.pk]), "tasks": list(exam.tasks.filter(is_active=True).order_by("position", "id").values("id", "status")), "message": "考试和学习任务已保存"})
            return redirect("exam_edit", pk=exam.pk)
        messages.success(request, "考试和学习任务已保存"); return redirect(f"{reverse('exam_list')}?type=active")
    if request.method == "POST" and request.headers.get("X-Requested-With") == "XMLHttpRequest":
        errors = [str(e) for values in form.errors.values() for e in values]
        errors += [str(e) for row in task_formset.errors for values in row.values() for e in values]
        return JsonResponse({"ok": False, "errors": errors or ["请检查填写内容"]}, status=422)
    chapters = list(dict.fromkeys(v.strip() for v in ExamTask.objects.filter(is_active=True).values_list("task_type", flat=True) if v.strip()))
    return render(request, "exams/form.html", {"form": form, "task_formset": task_formset, "title": "编辑考试" if obj else "新建考试", "exam": obj, "task_types": chapters, "priorities": [v for v, _ in ExamTask.PRIORITY], "task_statuses": ExamTask.STATUS})
def exam_detail(request, pk):
    return exam_form(request, pk)

@require_POST
def exam_delete(request, pk):
    exam=get_object_or_404(Exam,pk=pk); name=exam.name; exam.delete(); messages.success(request,f"考试“{name}”已删除"); return redirect("exam_list")
@require_POST
def exam_archive(request, pk):
    exam=get_object_or_404(Exam,pk=pk); exam.is_archived=request.POST.get("action")!="restore"; exam.save(update_fields=["is_archived","updated_at"]); return redirect(f"{reverse('exam_list')}?type={'active' if exam.is_archived else exam.exam_type}")
@require_POST
def exam_type_rename(request, pk):
    item=get_object_or_404(ExamType,pk=pk); name=request.POST.get("name","").strip()
    if not name: return JsonResponse({"ok":False,"error":"请输入类型名称"},status=422)
    if ExamType.objects.exclude(pk=pk).filter(name=name).exists(): return JsonResponse({"ok":False,"error":"该类型名称已存在"},status=422)
    item.name=name; item.save(update_fields=["name"]); return JsonResponse({"ok":True,"name":name,"slug":item.slug})
@require_POST
def exam_type_delete(request, pk):
    item=get_object_or_404(ExamType,pk=pk); count=Exam.objects.filter(exam_type=item.slug).count()
    if count: return JsonResponse({"ok":False,"error":f"该类型下还有 {count} 门考试，请先删除或更改考试类型"},status=409)
    slug=item.slug; item.delete(); return JsonResponse({"ok":True,"slug":slug})
