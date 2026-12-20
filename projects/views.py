import json
from datetime import date
from decimal import Decimal, InvalidOperation
from django.contrib import messages
from django.db import transaction
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from .forms import ProjectForm, ProjectTaskFormSet
from .models import Project, ProjectCostRate, ProjectModule, ProjectType
from .services import derived_task_status, mark_overdue_tasks, soft_delete, sync_task_schedule

def _cost_snapshot(project):
    rates = []
    planned_days = Decimal("0")
    actual_days = Decimal("0")
    planned_cost = Decimal("0")
    actual_cost = Decimal("0")
    for item in project.cost_rates.all():
        planned_days += item.planned_days
        actual_days += item.actual_days
        planned_cost += item.rate * item.planned_days
        actual_cost += item.rate * item.actual_days
        rates.append({
            "id": item.pk, "level": item.level, "rate": float(item.rate),
            "planned_days": float(item.planned_days), "actual_days": float(item.actual_days),
        })
    return {
        "unit": project.cost_unit if project.cost_unit in {"CNY", "USD"} else "CNY", "rates": rates,
        "planned_days": float(planned_days), "actual_days": float(actual_days),
        "planned_cost": float(planned_cost), "actual_cost": float(actual_cost),
    }

def _analysis_project(project):
    tasks = []
    for task in project.modules.filter(is_active=True).order_by("position", "id"):
        tasks.append({
            "id": task.pk, "name": task.name, "status": task.status,
            "status_label": task.get_status_display(),
            "start_date": task.start_date.isoformat() if task.start_date else "",
            "end_date": task.end_date.isoformat() if task.end_date else "",
            "forecast_end_date": task.forecast_end_date.isoformat() if task.forecast_end_date else "",
            "completed_at": task.completed_at.isoformat() if task.completed_at else "",
            "update_url": reverse("project_task_timeline_update", args=[task.pk]),
        })
    progress = project.progress
    return {
        "id": project.pk, "name": project.name,
        "start_date": project.start_date.isoformat() if project.start_date else "",
        "end_date": project.end_date.isoformat() if project.end_date else "",
        "progress": progress["percent"] or 0, "tasks": tasks,
        "cost": _cost_snapshot(project),
        "cost_update_url": reverse("project_cost_update", args=[project.pk]),
    }

def project_list(request):
    mark_overdue_tasks()
    kind = request.GET.get("type", "active")
    query = request.GET.get("q", "").strip()
    qs = Project.objects.all().order_by("-updated_at")
    if kind == "archived":
        qs = qs.filter(is_archived=True)
    elif kind not in ("active", "all"):
        qs = qs.filter(project_type=kind, is_archived=False)
    if query:
        qs = qs.filter(Q(name__icontains=query) | Q(goal__icontains=query))
    types = list(ProjectType.objects.all())
    types.sort(key=lambda item: (
        0 if item.slug == Project.WORK else 1 if item.slug == Project.PERSONAL else 2,
        item.position,
        item.id,
    ))
    type_counts = dict(Project.objects.filter(is_archived=False).values_list("project_type").annotate(total=Count("id")))
    total_type_counts = dict(Project.objects.values_list("project_type").annotate(total=Count("id")))
    for item in types:
        item.project_count = type_counts.get(item.slug, 0)
        item.total_project_count = total_type_counts.get(item.slug, 0)
    return render(request, "projects/list.html", {
        "projects": qs, "kind": kind, "query": query, "project_types": types,
        "all_count": Project.objects.count(),
        "active_count": Project.objects.filter(is_archived=False).count(),
        "archived_count": Project.objects.filter(is_archived=True).count(),
    })

def project_analysis_data(request):
    mark_overdue_tasks()
    projects = [_analysis_project(item) for item in Project.objects.filter(is_archived=False).order_by("-updated_at")]
    today = timezone.localdate()
    month_projects = Project.objects.filter(
        is_archived=False,
        updated_at__year=today.year,
        updated_at__month=today.month,
    ).order_by("-updated_at")
    month_ids = {item.pk for item in month_projects[:5]}
    month_recent = [item for item in projects if item["id"] in month_ids]
    return JsonResponse({"projects": projects, "recent": sorted(month_recent, key=lambda item: (-item["progress"], item["name"]))})

@require_POST
def project_cost_update(request, pk):
    project = get_object_or_404(Project, pk=pk)
    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"ok": False, "error": "数据格式不正确"}, status=422)
    unit = str(payload.get("unit") or "CNY").strip().upper()
    if unit not in {"CNY", "USD"}:
        return JsonResponse({"ok": False, "error": "币种仅支持人民币 CNY 或美元 USD"}, status=422)
    raw_rates = payload.get("rates", [])
    if not isinstance(raw_rates, list) or len(raw_rates) > 30:
        return JsonResponse({"ok": False, "error": "费率行数不能超过 30 行"}, status=422)
    rates = []
    seen = set()
    for index, raw in enumerate(raw_rates, 1):
        if not isinstance(raw, dict):
            return JsonResponse({"ok": False, "error": f"第 {index} 行数据不正确"}, status=422)
        level = str(raw.get("level") or "").strip()
        if not level:
            return JsonResponse({"ok": False, "error": f"第 {index} 行请输入级别"}, status=422)
        key = level.casefold()
        if key in seen:
            return JsonResponse({"ok": False, "error": f"级别“{level}”重复"}, status=422)
        seen.add(key)
        values = []
        for field, label in (("rate", "费率"), ("planned_days", "计划人天"), ("actual_days", "实际人天")):
            try:
                value = Decimal(str(raw.get(field, "0"))).quantize(Decimal("0.01"))
            except (InvalidOperation, ValueError, TypeError):
                return JsonResponse({"ok": False, "error": f"第 {index} 行{label}格式不正确"}, status=422)
            if value < 0:
                return JsonResponse({"ok": False, "error": f"第 {index} 行{label}不能为负数"}, status=422)
            values.append(value)
        rates.append(ProjectCostRate(project=project, level=level, rate=values[0], planned_days=values[1], actual_days=values[2], position=index - 1))
    with transaction.atomic():
        project.cost_unit = unit
        project.save(update_fields=["cost_unit", "updated_at"])
        project.cost_rates.all().delete()
        ProjectCostRate.objects.bulk_create(rates)
    return JsonResponse({"ok": True, "cost": _cost_snapshot(project)})

def project_form(request, pk=None):
    obj = get_object_or_404(Project, pk=pk) if pk else None
    if obj:
        mark_overdue_tasks(obj)
    form = ProjectForm(request.POST or None, instance=obj)
    task_formset = ProjectTaskFormSet(
        request.POST or None,
        instance=obj or Project(),
        prefix="tasks",
        queryset=ProjectModule.objects.filter(project=obj, is_active=True) if obj else ProjectModule.objects.none(),
        project_form=form,
    )
    if request.method == "POST" and form.is_valid() and task_formset.is_valid():
        with transaction.atomic():
            project = form.save()
            task_formset.instance = project
            task_formset.save(commit=False)
            for deleted in task_formset.deleted_objects:
                soft_delete(deleted)
            position = 0
            for task_form in task_formset.forms:
                if not task_form.cleaned_data or task_form.cleaned_data.get("DELETE"):
                    continue
                task = task_form.save(commit=False)
                was_completed = bool(task.pk and ProjectModule.objects.filter(pk=task.pk, status="completed").exists())
                task.project = project
                task.position = position
                task.is_active = True
                task.save()
                sync_task_schedule(task, timezone.localdate(), record_completion=not was_completed)
                position += 1
        if request.POST.get("action", "return") == "save":
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                tasks = list(project.modules.filter(is_active=True).order_by("position", "id").values("id", "status"))
                return JsonResponse({"ok": True, "edit_url": reverse("project_edit", args=[project.pk]), "tasks": tasks})
            return redirect("project_edit", pk=project.pk)
        messages.success(request, "项目和工作任务已保存")
        return redirect(f"{reverse('project_list')}?type=active")
    if request.method == "POST" and request.headers.get("X-Requested-With") == "XMLHttpRequest":
        errors = []
        for error_list in form.errors.values():
            errors.extend(str(error) for error in error_list)
        for error_list in task_formset.errors:
            for field_errors in error_list.values():
                errors.extend(str(error) for error in field_errors)
        errors.extend(str(error) for error in task_formset.non_form_errors())
        return JsonResponse({"ok": False, "errors": errors or ["请检查填写内容"]}, status=422)
    raw_task_types = ProjectModule.objects.filter(is_active=True).values_list("task_type", flat=True)
    task_types = list(dict.fromkeys(value.strip() for value in raw_task_types if value.strip()))
    priorities = [item[0] for item in ProjectModule.PRIORITY]
    return render(request, "projects/form.html", {
        "form": form, "task_formset": task_formset, "title": "编辑项目" if obj else "新建项目", "project": obj,
        "task_types": task_types, "priorities": priorities, "task_statuses": ProjectModule.STATUS,
    })

@require_POST
def project_delete(request, pk):
    project = get_object_or_404(Project, pk=pk)
    project_name = project.name
    project.delete()
    messages.success(request, f"项目“{project_name}”已删除")
    return redirect("project_list")

@require_POST
def project_archive(request, pk):
    project = get_object_or_404(Project, pk=pk)
    project.is_archived = request.POST.get("action") != "restore"
    project.save(update_fields=["is_archived", "updated_at"])
    messages.success(request, f"项目“{project.name}”已{'归档' if project.is_archived else '恢复'}")
    return redirect(f"{reverse('project_list')}?type={'active' if project.is_archived else project.project_type}")

@require_POST
def project_task_timeline_update(request, pk):
    task = get_object_or_404(ProjectModule, pk=pk, is_active=True)
    try:
        payload = json.loads(request.body or "{}")
        end_date = date.fromisoformat(payload.get("end_date", ""))
    except (ValueError, TypeError, json.JSONDecodeError):
        return JsonResponse({"ok": False, "error": "日期格式不正确"}, status=422)
    if not task.start_date or not task.end_date:
        return JsonResponse({"ok": False, "error": "请先补充任务的开始和结束日期"}, status=422)
    if end_date < task.start_date:
        return JsonResponse({"ok": False, "error": "预计结束日期不能早于任务开始日期"}, status=422)
    if task.status == "completed":
        task.completed_at = end_date
        task.save(update_fields=["completed_at", "updated_at"])
    else:
        task.forecast_end_date = end_date
        task.status = derived_task_status(task, timezone.localdate())
        task.save(update_fields=["forecast_end_date", "status", "updated_at"])
    return JsonResponse({
        "ok": True, "end_date": end_date.isoformat(), "status": task.status,
        "status_label": task.get_status_display(), "completed": task.status == "completed",
    })

@require_POST
def project_type_rename(request, pk):
    project_type = get_object_or_404(ProjectType, pk=pk)
    if project_type.is_system or project_type.slug in (Project.WORK, Project.PERSONAL):
        return JsonResponse({"ok": False, "error": "默认类型不可改名"}, status=403)
    name = request.POST.get("name", "").strip()
    if not name:
        return JsonResponse({"ok": False, "error": "请输入类型名称"}, status=422)
    if ProjectType.objects.exclude(pk=pk).filter(name=name).exists():
        return JsonResponse({"ok": False, "error": "该类型名称已存在"}, status=422)
    project_type.name = name
    project_type.save(update_fields=["name"])
    return JsonResponse({"ok": True, "name": name, "slug": project_type.slug})

@require_POST
def project_type_delete(request, pk):
    project_type = get_object_or_404(ProjectType, pk=pk)
    if project_type.is_system or project_type.slug in (Project.WORK, Project.PERSONAL):
        return JsonResponse({"ok": False, "error": "默认类型不可删除"}, status=403)
    count = Project.objects.filter(project_type=project_type.slug).count()
    if count:
        return JsonResponse({"ok": False, "error": f"该类型下还有 {count} 个项目，请先删除或更改项目类型"}, status=409)
    project_type.delete()
    return JsonResponse({"ok": True, "slug": project_type.slug})

def project_detail(request, pk):
    get_object_or_404(Project, pk=pk)
    return redirect("project_edit", pk=pk)
