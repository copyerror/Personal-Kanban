from django import forms
from django.forms import BaseInlineFormSet, inlineformset_factory
from .models import Project, ProjectModule, ProjectType

class StyledModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values(): field.widget.attrs.setdefault("class", "form-control")

class ProjectForm(StyledModelForm):
    project_type = forms.ChoiceField(label="项目类型")
    new_project_type = forms.CharField(
        label="新类型名称",
        required=False,
        max_length=30,
        help_text="需要其他分类时填写，例如：学习、家庭、创业。",
    )

    class Meta:
        model = Project
        fields = ["name", "project_type", "goal", "start_date", "end_date", "is_archived"]
        widgets = {
            "goal": forms.Textarea(attrs={"rows": 4, "placeholder": "这个项目希望达成什么？"}),
            "start_date": forms.DateInput(format="%Y-%m-%d", attrs={"type":"date"}),
            "end_date": forms.DateInput(format="%Y-%m-%d", attrs={"type":"date"}),
            "is_archived": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        types = list(ProjectType.objects.all())
        self.fields["project_type"].choices = [(item.slug, item.name) for item in types] + [("__new__", "+ 创建新类型")]
        self.fields["project_type"].widget.attrs["class"] = "form-select"
        if self.instance and self.instance.pk and not any(item.slug == self.instance.project_type for item in types):
            self.fields["project_type"].choices.insert(0, (self.instance.project_type, self.instance.project_type))

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("project_type") == "__new__" and not cleaned.get("new_project_type", "").strip():
            self.add_error("new_project_type", "请输入新类型名称。")
        return cleaned

    def save(self, commit=True):
        project = super().save(commit=False)
        if self.cleaned_data["project_type"] == "__new__":
            name = self.cleaned_data["new_project_type"].strip()
            project_type, _ = ProjectType.objects.get_or_create(name=name)
            project.project_type = project_type.slug
        else:
            project.project_type = self.cleaned_data["project_type"]
        if commit:
            project.save()
        return project

class ProjectModuleForm(StyledModelForm):
    priority = forms.ChoiceField(
        label="优先级",
        choices=[(value, value) for value, _ in ProjectModule.PRIORITY],
        initial="P0",
    )

    class Meta:
        model = ProjectModule
        fields = ["name", "start_date", "end_date", "task_type", "priority", "status", "note", "position"]
        widgets = {
            "start_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "end_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "position": forms.HiddenInput(),
        }

class BaseProjectTaskFormSet(BaseInlineFormSet):
    def __init__(self, *args, project_form=None, **kwargs):
        self.project_form = project_form
        super().__init__(*args, **kwargs)

    def clean(self):
        super().clean()
        project_start = self.project_form.cleaned_data.get("start_date") if self.project_form and hasattr(self.project_form, "cleaned_data") else self.instance.start_date
        project_end = self.project_form.cleaned_data.get("end_date") if self.project_form and hasattr(self.project_form, "cleaned_data") else self.instance.end_date
        for task_form in self.forms:
            data = getattr(task_form, "cleaned_data", None)
            if not data or data.get("DELETE"):
                continue
            task_start, task_end = data.get("start_date"), data.get("end_date")
            if project_start and task_start and task_start < project_start:
                task_form.add_error("start_date", "任务开始日期不能早于项目开始日期。")
            if project_end and task_end and task_end > project_end:
                task_form.add_error("end_date", "任务结束日期不能晚于项目结束日期。")

ProjectTaskFormSet = inlineformset_factory(
    Project,
    ProjectModule,
    form=ProjectModuleForm,
    formset=BaseProjectTaskFormSet,
    extra=0,
    can_delete=True,
)
