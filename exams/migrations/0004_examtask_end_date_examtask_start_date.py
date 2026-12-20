from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("exams", "0003_alter_examtask_status")]

    operations = [
        migrations.AddField(
            model_name="examtask",
            name="end_date",
            field=models.DateField(blank=True, null=True, verbose_name="结束日期"),
        ),
        migrations.AddField(
            model_name="examtask",
            name="start_date",
            field=models.DateField(blank=True, null=True, verbose_name="开始日期"),
        ),
    ]
