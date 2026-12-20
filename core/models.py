from django.core.validators import MaxLengthValidator, MinLengthValidator
from django.db import models

class SiteSetting(models.Model):
    site_name = models.CharField("看板名称", max_length=30, default="我的工作室", validators=[MinLengthValidator(1), MaxLengthValidator(30)])
    timezone = models.CharField("时区", max_length=64, default="Asia/Shanghai")
    updated_at = models.DateTimeField(auto_now=True)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

