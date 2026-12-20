from django import forms
from django.forms import BaseInlineFormSet, inlineformset_factory
from .models import Exam, ExamTask, ExamType

class StyledForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values(): f.widget.attrs.setdefault("class", "form-control")
class ExamForm(StyledForm):
    exam_type = forms.ChoiceField(label="考试类型", required=False)
    new_exam_type = forms.CharField(label="新类型名称", required=False, max_length=30, help_text="需要其他分类时填写，例如：职业资格、语言、升学。")

    class Meta:
        model = Exam
        fields = ["name", "exam_type", "goal", "start_date", "end_date", "exam_date", "is_archived"]
        widgets = {
            "goal": forms.Textarea(attrs={"rows": 4, "placeholder": "这门考试希望达到什么目标？"}),
            "start_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "end_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "exam_date": forms.HiddenInput(),
            "is_archived": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        types = list(ExamType.objects.all())
        self.fields["exam_type"].choices = [(item.slug, item.name) for item in types] + [("__new__", "+ 创建新类型")]
        self.fields["exam_type"].widget.attrs["class"] = "form-select"
        if self.instance and self.instance.pk and not any(item.slug == self.instance.exam_type for item in types):
            self.fields["exam_type"].choices.insert(0, (self.instance.exam_type, self.instance.exam_type))

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("exam_type"): cleaned["exam_type"] = self.instance.exam_type or "其他"
        if cleaned.get("exam_type") == "__new__" and not cleaned.get("new_exam_type", "").strip():
            self.add_error("new_exam_type", "请输入新类型名称。")
        return cleaned

    def save(self, commit=True):
        exam = super().save(commit=False)
        if self.cleaned_data["exam_type"] == "__new__":
            item, _ = ExamType.objects.get_or_create(name=self.cleaned_data["new_exam_type"].strip())
            exam.exam_type = item.slug
        else:
            exam.exam_type = self.cleaned_data["exam_type"]
        exam.exam_date = exam.end_date or exam.start_date or exam.exam_date
        if commit: exam.save()
        return exam

class ExamTaskForm(StyledForm):
    priority = forms.ChoiceField(label="优先级", choices=[(value, value) for value, _ in ExamTask.PRIORITY], initial="P0")

    class Meta:
        model = ExamTask
        fields = ["name", "start_date", "end_date", "task_type", "priority", "status", "note", "position"]
        widgets = {
            "start_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "end_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "position": forms.HiddenInput(),
        }

class BaseExamTaskFormSet(BaseInlineFormSet):
    def __init__(self, *args, exam_form=None, **kwargs):
        self.exam_form = exam_form
        super().__init__(*args, **kwargs)

    def clean(self):
        super().clean()
        exam_start = self.exam_form.cleaned_data.get("start_date") if self.exam_form and hasattr(self.exam_form, "cleaned_data") else self.instance.start_date
        exam_end = self.exam_form.cleaned_data.get("end_date") if self.exam_form and hasattr(self.exam_form, "cleaned_data") else self.instance.end_date
        for task_form in self.forms:
            data = getattr(task_form, "cleaned_data", None)
            if not data or data.get("DELETE"):
                continue
            task_start, task_end = data.get("start_date"), data.get("end_date")
            if exam_start and task_start and task_start < exam_start:
                task_form.add_error("start_date", "任务开始日期不能早于考试开始日期。")
            if exam_end and task_end and task_end > exam_end:
                task_form.add_error("end_date", "任务结束日期不能晚于考试结束日期。")

ExamTaskFormSet = inlineformset_factory(Exam, ExamTask, form=ExamTaskForm, formset=BaseExamTaskFormSet, extra=0, can_delete=True)
