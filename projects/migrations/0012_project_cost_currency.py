from django.db import migrations, models


def normalize_currency(apps, schema_editor):
    Project = apps.get_model("projects", "Project")
    Project.objects.filter(cost_unit__in=["元", "人民币", "RMB"]).update(cost_unit="CNY")
    Project.objects.filter(cost_unit__in=["美元", "$", "美金"]).update(cost_unit="USD")
    Project.objects.exclude(cost_unit__in=["CNY", "USD"]).update(cost_unit="CNY")


class Migration(migrations.Migration):
    dependencies = [("projects", "0011_project_cost")]
    operations = [
        migrations.RunPython(normalize_currency, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="project",
            name="cost_unit",
            field=models.CharField(default="CNY", max_length=10, verbose_name="成本币种"),
        ),
    ]
