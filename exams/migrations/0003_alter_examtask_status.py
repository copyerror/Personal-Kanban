from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("exams", "0002_examtype_exam_end_date_exam_exam_type_exam_goal_and_more")]

    operations = [
        migrations.AlterField(
            model_name="examtask",
            name="status",
            field=models.CharField(
                choices=[
                    ("not_started", "未开始"),
                    ("in_progress", "进行中"),
                    ("blocked", "已逾期"),
                    ("completed", "已完成"),
                ],
                default="not_started",
                max_length=20,
                verbose_name="状态",
            ),
        ),
    ]
