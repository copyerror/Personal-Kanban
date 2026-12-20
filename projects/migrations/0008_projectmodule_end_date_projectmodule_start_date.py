from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("projects", "0007_alter_projectmodule_status")]

    operations = [
        migrations.AddField(
            model_name="projectmodule",
            name="end_date",
            field=models.DateField(blank=True, null=True, verbose_name="结束日期"),
        ),
        migrations.AddField(
            model_name="projectmodule",
            name="start_date",
            field=models.DateField(blank=True, null=True, verbose_name="开始日期"),
        ),
    ]
