from django.db import migrations


def seed_project_types(apps, schema_editor):
    ProjectType = apps.get_model("projects", "ProjectType")
    ProjectType.objects.get_or_create(name="工作", defaults={"slug": "work", "position": 0, "is_system": True})
    ProjectType.objects.get_or_create(name="个人", defaults={"slug": "personal", "position": 1, "is_system": True})


class Migration(migrations.Migration):
    dependencies = [("projects", "0002_projecttype_alter_project_project_type")]
    operations = [migrations.RunPython(seed_project_types, migrations.RunPython.noop)]
