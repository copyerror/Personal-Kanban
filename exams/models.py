from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

class ExamType(models.Model):
    name = models.CharField("类型名称", max_length=30, unique=True)
    slug = models.SlugField(max_length=50, unique=True, allow_unicode=True)
    position = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta: ordering = ["position", "id"]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name, allow_unicode=True) or "exam-type"
            slug, index = base, 2
            while ExamType.objects.exclude(pk=self.pk).filter(slug=slug).exists():
                slug, index = f"{base}-{index}", index + 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self): return self.name

class Exam(models.Model):
    name = models.CharField("考试名称", max_length=120)
    exam_date = models.DateField("考试日期", null=True, blank=True)
    exam_type = models.CharField("考试类型", max_length=50, default="其他")
    goal = models.TextField("目标", blank=True)
    start_date = models.DateField("开始日期", null=True, blank=True)
    end_date = models.DateField("结束日期", null=True, blank=True)
    notes = models.TextField("备注", blank=True)
    is_archived = models.BooleanField("已归档", default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({"end_date": "结束日期不得早于开始日期。"})

    @property
    def countdown(self):
        target = self.end_date or self.exam_date
        if not target: return ""
        days = (target - timezone.localdate()).days
        return "今天考试" if days == 0 else (f"还有 {days} 天" if days > 0 else f"已结束 {abs(days)} 天")
    @property
    def progress(self):
        qs = self.tasks.filter(is_active=True)
        if not qs.exists(): qs = ExamModule.objects.filter(subject__exam=self, is_active=True)
        total = qs.count(); completed = qs.filter(status="completed").count()
        return {"total": total, "completed": completed, "percent": round(completed * 100 / total) if total else None}
    def __str__(self): return self.name

    @property
    def type_name(self):
        item = ExamType.objects.filter(slug=self.exam_type).first()
        return item.name if item else self.exam_type

class ExamTask(models.Model):
    STATUS = [("not_started", "未开始"), ("in_progress", "进行中"), ("blocked", "已逾期"), ("completed", "已完成")]
    PRIORITY = [("P0", "P0 · 紧急"), ("P1", "P1 · 高"), ("P2", "P2 · 中"), ("P3", "P3 · 低")]
    exam = models.ForeignKey(Exam, related_name="tasks", on_delete=models.CASCADE)
    name = models.CharField("任务名称", max_length=160)
    task_type = models.CharField("章节", max_length=50, default="自定义")
    priority = models.CharField("优先级", max_length=30, default="P0")
    status = models.CharField("状态", max_length=20, choices=STATUS, default="not_started")
    start_date = models.DateField("开始日期", null=True, blank=True)
    end_date = models.DateField("结束日期", null=True, blank=True)
    note = models.CharField("备注", max_length=300, blank=True)
    position = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["position", "id"]
        indexes = [models.Index(fields=["exam", "is_active", "position"])]

    def clean(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({"end_date": "任务结束日期不能早于任务开始日期。"})

class Subject(models.Model):
    exam = models.ForeignKey(Exam, related_name="subjects", on_delete=models.CASCADE)
    name = models.CharField("科目名称", max_length=120)
    position = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta: ordering = ["position", "id"]
    @property
    def progress(self):
        qs = self.modules.filter(is_active=True); total = qs.count(); completed = qs.filter(status="completed").count()
        return {"total": total, "completed": completed, "percent": round(completed * 100 / total) if total else None}

class ExamModule(models.Model):
    STATUS = [("not_started", "未开始"), ("in_progress", "进行中"), ("completed", "已完成")]
    subject = models.ForeignKey(Subject, related_name="modules", on_delete=models.CASCADE)
    name = models.CharField("复习内容", max_length=160)
    status = models.CharField("状态", max_length=20, choices=STATUS, default="not_started")
    position = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ["position", "id"]
        indexes = [models.Index(fields=["subject", "is_active", "position"])]
