from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

class ProjectType(models.Model):
    name = models.CharField("类型名称", max_length=30, unique=True)
    slug = models.SlugField(max_length=50, unique=True, allow_unicode=True)
    position = models.PositiveIntegerField(default=0)
    is_system = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["position", "id"]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name, allow_unicode=True) or "project-type"
            slug = base
            index = 2
            while ProjectType.objects.exclude(pk=self.pk).filter(slug=slug).exists():
                slug = f"{base}-{index}"
                index += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class Project(models.Model):
    WORK, PERSONAL = "work", "personal"
    name = models.CharField("项目名称", max_length=120)
    project_type = models.CharField("类型", max_length=50, default=PERSONAL)
    goal = models.TextField("目标", blank=True)
    start_date = models.DateField("开始日期", null=True, blank=True)
    end_date = models.DateField("结束日期", null=True, blank=True)
    cost_unit = models.CharField("成本币种", max_length=10, default="CNY")
    is_archived = models.BooleanField("已归档", default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({"end_date": "结束日期不得早于开始日期。"})

    @property
    def progress(self):
        modules = self.modules.filter(is_active=True)
        total = modules.count(); completed = modules.filter(status="completed").count()
        return {"total": total, "completed": completed, "percent": round(completed * 100 / total) if total else None}

    @property
    def countdown(self):
        if not self.end_date: return ""
        days = (self.end_date - timezone.localdate()).days
        return "今天结束" if days == 0 else (f"还有 {days} 天" if days > 0 else f"已结束 {abs(days)} 天")

    def __str__(self): return self.name

    @property
    def type_name(self):
        project_type = ProjectType.objects.filter(slug=self.project_type).first()
        return project_type.name if project_type else self.project_type

class ProjectCostRate(models.Model):
    project = models.ForeignKey(Project, related_name="cost_rates", on_delete=models.CASCADE)
    level = models.CharField("级别", max_length=30)
    rate = models.DecimalField("费率/人天", max_digits=14, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    planned_days = models.DecimalField("计划人天", max_digits=10, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    actual_days = models.DecimalField("实际人天", max_digits=10, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    position = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["position", "id"]
        constraints = [models.UniqueConstraint(fields=["project", "level"], name="unique_project_cost_rate_level")]

    def __str__(self):
        return f"{self.project} · {self.level}"

class ProjectModule(models.Model):
    STATUS = [("not_started", "未开始"), ("in_progress", "进行中"), ("blocked", "已逾期"), ("completed", "已完成")]
    PRIORITY = [("P0", "P0 · 紧急"), ("P1", "P1 · 高"), ("P2", "P2 · 中"), ("P3", "P3 · 低")]
    project = models.ForeignKey(Project, related_name="modules", on_delete=models.CASCADE)
    name = models.CharField("任务名称", max_length=160)
    task_type = models.CharField("任务类型", max_length=50, default="自定义")
    priority = models.CharField("优先级", max_length=30, default="P0")
    status = models.CharField("状态", max_length=20, choices=STATUS, default="not_started")
    start_date = models.DateField("开始日期", null=True, blank=True)
    end_date = models.DateField("结束日期", null=True, blank=True)
    forecast_end_date = models.DateField("预计结束日期", null=True, blank=True)
    completed_at = models.DateField("完成日期", null=True, blank=True)
    note = models.CharField("备注", max_length=300, blank=True)
    position = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ["position", "id"]
        indexes = [models.Index(fields=["project", "is_active", "position"])]

    def clean(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({"end_date": "任务结束日期不能早于任务开始日期。"})
        if self.start_date and self.forecast_end_date and self.forecast_end_date < self.start_date:
            raise ValidationError({"forecast_end_date": "预计结束日期不能早于任务开始日期。"})
