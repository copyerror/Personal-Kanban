from django import forms
from .models import SiteSetting

class SiteSettingForm(forms.ModelForm):
    class Meta:
        model = SiteSetting
        fields = ["site_name"]
        widgets = {"site_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "例如：我的工作室"})}
