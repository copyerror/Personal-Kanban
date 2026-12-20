from datetime import date, datetime, timedelta
from unittest.mock import patch
import pytest
from django.db import transaction
from django.urls import reverse
from django.utils import timezone
from exams.models import Exam, ExamTask, ExamType
from interests.models import InterestItem, Tag
from projects.models import Project, ProjectCostRate, ProjectModule, ProjectType
from projects.services import soft_delete

pytestmark = pytest.mark.django_db

def test_project_progress_counts_only_active_completed():
    p=Project.objects.create(name="P",project_type="work")
    ProjectModule.objects.create(project=p,name="完成",status="completed")
    ProjectModule.objects.create(project=p,name="进行",status="in_progress")
    ProjectModule.objects.create(project=p,name="删除",status="completed",is_active=False)
    assert p.progress=={"total":2,"completed":1,"percent":50}

@patch("exams.models.timezone.localdate",return_value=date(2030,1,10))
def test_countdown(mock_date):
    assert Exam(name="today",exam_date=date(2030,1,10)).countdown=="今天考试"
    assert Exam(name="future",exam_date=date(2030,1,13)).countdown=="还有 3 天"
    assert Exam(name="past",exam_date=date(2030,1,8)).countdown=="已结束 2 天"
    assert Exam(name="range",start_date=date(2030,1,11),end_date=date(2030,1,15)).countdown=="还有 5 天"

@patch("projects.models.timezone.localdate",return_value=date(2030,1,10))
def test_project_countdown_uses_end_date(mock_date):
    assert Project(name="future",end_date=date(2030,1,13)).countdown=="还有 3 天"
    assert Project(name="today",end_date=date(2030,1,10)).countdown=="今天结束"
    assert Project(name="past",end_date=date(2030,1,8)).countdown=="已结束 2 天"
    assert Project(name="undated").countdown==""

def test_tag_normalization_and_multi_tag_search(client):
    a=Tag.objects.create(name=" Python "); assert a.normalized_name=="python"
    with pytest.raises(Exception), transaction.atomic(): Tag.objects.create(name="PYTHON")
    b=Tag.objects.create(name="机器 学习")
    both=InterestItem.objects.create(item_type="course",title="Both"); both.tags.set([a,b])
    only=InterestItem.objects.create(item_type="article",title="Only"); only.tags.add(a)
    response=client.get(reverse("interest_list"),{"tag":["python","机器 学习"]})
    assert b"Both" in response.content and b"Only" not in response.content

def test_site_name_used_immediately(client):
    response=client.post(reverse("settings"),{"site_name":"安静工作台","timezone":"Asia/Shanghai"},follow=True)
    assert "安静工作台" in response.content.decode()

def test_create_custom_project_type(client):
    response=client.post(reverse("project_new"),{"name":"读书计划","project_type":"__new__","new_project_type":"学习","goal":"读完专业书","start_date":"","end_date":"","tasks-TOTAL_FORMS":"0","tasks-INITIAL_FORMS":"0","tasks-MIN_NUM_FORMS":"0","tasks-MAX_NUM_FORMS":"1000"})
    project=Project.objects.get(name="读书计划")
    assert response.status_code==302 and response.url==f'{reverse("project_list")}?type=active'
    assert project.type_name=="学习" and ProjectType.objects.filter(name="学习").exists()

def test_create_project_with_tasks_and_edit_returns_all(client):
    ProjectType.objects.get_or_create(name="个人",slug="personal")
    data={"name":"整合页面","project_type":"personal","new_project_type":"","goal":"验证任务","start_date":"","end_date":"","tasks-TOTAL_FORMS":"2","tasks-INITIAL_FORMS":"0","tasks-MIN_NUM_FORMS":"0","tasks-MAX_NUM_FORMS":"1000","tasks-0-name":"需求设计","tasks-0-task_type":"设计","tasks-0-priority":"P1","tasks-0-status":"in_progress","tasks-0-position":"0","tasks-1-name":"开发实现","tasks-1-task_type":"开发","tasks-1-priority":"P3","tasks-1-status":"blocked","tasks-1-position":"1"}
    response=client.post(reverse("project_new"),data)
    project=Project.objects.get(name="整合页面")
    assert response.url==f'{reverse("project_list")}?type=active'
    assert list(project.modules.values_list("name","position"))==[("需求设计",0),("开发实现",1)]
    data.update({"name":"整合页面（已编辑）","tasks-INITIAL_FORMS":"2","tasks-0-id":str(project.modules.all()[0].pk),"tasks-1-id":str(project.modules.all()[1].pk)})
    response=client.post(reverse("project_edit",args=[project.pk]),data)
    assert response.url==f'{reverse("project_list")}?type=active'

def test_project_editor_batch_delete_soft_deletes_task(client):
    ProjectType.objects.get_or_create(name="工作",slug="work")
    project=Project.objects.create(name="删除任务测试",project_type="work")
    task=ProjectModule.objects.create(project=project,name="待删除",task_type="开发",priority="P2",position=0)
    data={"name":project.name,"project_type":"work","new_project_type":"","goal":"","start_date":"","end_date":"","tasks-TOTAL_FORMS":"1","tasks-INITIAL_FORMS":"1","tasks-MIN_NUM_FORMS":"0","tasks-MAX_NUM_FORMS":"1000","tasks-0-id":str(task.pk),"tasks-0-name":task.name,"tasks-0-task_type":task.task_type,"tasks-0-priority":task.priority,"tasks-0-status":task.status,"tasks-0-position":"0","tasks-0-DELETE":"on"}
    response=client.post(reverse("project_edit",args=[project.pk]),data)
    task.refresh_from_db()
    assert response.url==f'{reverse("project_list")}?type=active' and task.is_active is False and task.deleted_at is not None

def test_project_detail_redirects_to_unified_editor(client):
    project=Project.objects.create(name="统一入口",project_type="personal")
    response=client.get(reverse("project_detail",args=[project.pk]))
    assert response.status_code==302 and response.url==reverse("project_edit",args=[project.pk])

def test_project_editor_ajax_save_stays_on_page(client):
    ProjectType.objects.get_or_create(name="工作",slug="work")
    data={"name":"静止保存","project_type":"work","new_project_type":"","goal":"","start_date":"","end_date":"","tasks-TOTAL_FORMS":"1","tasks-INITIAL_FORMS":"0","tasks-MIN_NUM_FORMS":"0","tasks-MAX_NUM_FORMS":"1000","tasks-0-name":"任务","tasks-0-task_type":"开发","tasks-0-priority":"P0","tasks-0-status":"not_started","tasks-0-note":"需要确认范围","tasks-0-position":"0","action":"save"}
    response=client.post(reverse("project_new"),data,HTTP_X_REQUESTED_WITH="XMLHttpRequest")
    payload=response.json(); project=Project.objects.get(name="静止保存")
    assert response.status_code==200 and payload["edit_url"]==reverse("project_edit",args=[project.pk])
    assert payload["tasks"][0]["id"]==project.modules.get().pk and project.modules.get().note=="需要确认范围"

def test_exam_unified_editor_creates_task(client):
    ExamType.objects.get_or_create(name="职业考试",slug="career")
    data={"name":"资格考试","exam_type":"career","new_exam_type":"","goal":"通过考试","start_date":"2030-06-01","end_date":"2030-06-02","exam_date":"","tasks-TOTAL_FORMS":"1","tasks-INITIAL_FORMS":"0","tasks-MIN_NUM_FORMS":"0","tasks-MAX_NUM_FORMS":"1000","tasks-0-name":"复习第一章","tasks-0-task_type":"第一章","tasks-0-priority":"P0","tasks-0-status":"not_started","tasks-0-note":"重点","tasks-0-position":"0","action":"save"}
    response=client.post(reverse("exam_new"),data,HTTP_X_REQUESTED_WITH="XMLHttpRequest")
    exam=Exam.objects.get(name="资格考试")
    assert response.status_code==200 and response.json()["edit_url"]==reverse("exam_edit",args=[exam.pk])
    assert exam.tasks.get().name=="复习第一章"
    editor=client.get(reverse("exam_edit",args=[exam.pk])).content.decode()
    assert 'name="start_date" value="2030-06-01"' in editor and 'name="end_date" value="2030-06-02"' in editor

@patch("exams.views.timezone.localdate",return_value=date(2030,6,10))
def test_exam_task_dates_save_and_overdue_status(mock_date,client):
    ExamType.objects.get_or_create(name="职业考试",slug="career")
    data={"name":"学习任务日期考试","exam_type":"career","new_exam_type":"","goal":"","start_date":"2030-06-01","end_date":"2030-06-30","exam_date":"","tasks-TOTAL_FORMS":"1","tasks-INITIAL_FORMS":"0","tasks-MIN_NUM_FORMS":"0","tasks-MAX_NUM_FORMS":"1000","tasks-0-name":"逾期学习任务","tasks-0-start_date":"2030-06-01","tasks-0-end_date":"2030-06-09","tasks-0-task_type":"第一章","tasks-0-priority":"P0","tasks-0-status":"in_progress","tasks-0-note":"","tasks-0-position":"0","action":"save"}
    response=client.post(reverse("exam_new"),data,HTTP_X_REQUESTED_WITH="XMLHttpRequest")
    task=ExamTask.objects.get(name="逾期学习任务")
    assert response.status_code==200 and task.start_date.isoformat()=="2030-06-01" and task.end_date.isoformat()=="2030-06-09"
    assert task.status=="blocked" and response.json()["tasks"][0]["status"]=="blocked"

def test_exam_task_dates_must_stay_inside_exam_dates(client):
    ExamType.objects.get_or_create(name="职业考试",slug="career")
    data={"name":"学习任务边界考试","exam_type":"career","new_exam_type":"","goal":"","start_date":"2030-06-10","end_date":"2030-06-20","exam_date":"","tasks-TOTAL_FORMS":"1","tasks-INITIAL_FORMS":"0","tasks-MIN_NUM_FORMS":"0","tasks-MAX_NUM_FORMS":"1000","tasks-0-name":"越界学习任务","tasks-0-start_date":"2030-06-09","tasks-0-end_date":"2030-06-21","tasks-0-task_type":"第一章","tasks-0-priority":"P0","tasks-0-status":"not_started","tasks-0-note":"","tasks-0-position":"0","action":"save"}
    response=client.post(reverse("exam_new"),data,HTTP_X_REQUESTED_WITH="XMLHttpRequest")
    errors=response.json()["errors"]
    assert response.status_code==422 and "任务开始日期不能早于考试开始日期。" in errors
    assert "任务结束日期不能晚于考试结束日期。" in errors and not Exam.objects.filter(name="学习任务边界考试").exists()

def test_project_date_fields_round_trip_to_edit_form(client):
    ProjectType.objects.get_or_create(name="工作",slug="work")
    data={"name":"日期回填项目","project_type":"work","new_project_type":"","goal":"日期测试","start_date":"2030-07-01","end_date":"2030-07-03","tasks-TOTAL_FORMS":"0","tasks-INITIAL_FORMS":"0","tasks-MIN_NUM_FORMS":"0","tasks-MAX_NUM_FORMS":"1000"}
    response=client.post(reverse("project_new"),data)
    project=Project.objects.get(name="日期回填项目")
    editor=client.get(reverse("project_edit",args=[project.pk])).content.decode()
    assert response.status_code==302 and project.start_date.isoformat()=="2030-07-01" and project.end_date.isoformat()=="2030-07-03"
    assert 'name="start_date" value="2030-07-01"' in editor and 'name="end_date" value="2030-07-03"' in editor

@patch("projects.views.timezone.localdate",return_value=date(2030,7,10))
def test_project_task_dates_save_and_overdue_status(mock_date,client):
    ProjectType.objects.get_or_create(name="工作",slug="work")
    data={"name":"任务日期项目","project_type":"work","new_project_type":"","goal":"","start_date":"2030-07-01","end_date":"2030-07-31","tasks-TOTAL_FORMS":"1","tasks-INITIAL_FORMS":"0","tasks-MIN_NUM_FORMS":"0","tasks-MAX_NUM_FORMS":"1000","tasks-0-name":"逾期任务","tasks-0-start_date":"2030-07-01","tasks-0-end_date":"2030-07-09","tasks-0-task_type":"开发","tasks-0-priority":"P0","tasks-0-status":"in_progress","tasks-0-note":"","tasks-0-position":"0","action":"save"}
    response=client.post(reverse("project_new"),data,HTTP_X_REQUESTED_WITH="XMLHttpRequest")
    task=ProjectModule.objects.get(name="逾期任务")
    assert response.status_code==200 and task.start_date.isoformat()=="2030-07-01" and task.end_date.isoformat()=="2030-07-09"
    assert task.status=="blocked" and response.json()["tasks"][0]["status"]=="blocked"

def test_project_task_dates_must_stay_inside_project_dates(client):
    ProjectType.objects.get_or_create(name="工作",slug="work")
    data={"name":"日期边界项目","project_type":"work","new_project_type":"","goal":"","start_date":"2030-07-10","end_date":"2030-07-20","tasks-TOTAL_FORMS":"1","tasks-INITIAL_FORMS":"0","tasks-MIN_NUM_FORMS":"0","tasks-MAX_NUM_FORMS":"1000","tasks-0-name":"越界任务","tasks-0-start_date":"2030-07-09","tasks-0-end_date":"2030-07-21","tasks-0-task_type":"开发","tasks-0-priority":"P0","tasks-0-status":"not_started","tasks-0-note":"","tasks-0-position":"0","action":"save"}
    response=client.post(reverse("project_new"),data,HTTP_X_REQUESTED_WITH="XMLHttpRequest")
    errors=response.json()["errors"]
    assert response.status_code==422 and "任务开始日期不能早于项目开始日期。" in errors
    assert "任务结束日期不能晚于项目结束日期。" in errors and not Project.objects.filter(name="日期边界项目").exists()

def test_task_filter_labels_match_editor_context(client):
    project=client.get(reverse("project_new")).content.decode()
    exam=client.get(reverse("exam_new")).content.decode()
    assert 'data-all-label="全部类型"' in project and '全部备注' in project
    assert 'data-all-label="全部章节"' in exam and '全部备注' in exam
    assert '<option value="blocked">已逾期</option>' in project and '已阻塞' not in project
    assert '<option value="blocked">已逾期</option>' in exam and '已阻塞' not in exam

def test_interest_search_and_batch_delete(client):
    keep=InterestItem.objects.create(item_type="article",title="AI文章",summary="大模型")
    remove=InterestItem.objects.create(item_type="course",title="临时课程")
    tag=Tag.objects.create(name="人工智能");keep.tags.add(tag)
    assert "AI文章" in client.get(reverse("interest_list"),{"q":"人工智能"}).content.decode()
    client.post(reverse("interest_batch_delete"),{"selected_items":[remove.pk],"type":"active"})
    assert InterestItem.objects.filter(pk=keep.pk).exists() and not InterestItem.objects.filter(pk=remove.pk).exists()

def test_interest_search_uses_managed_history_ui(client):
    html=client.get(reverse("interest_list")).content.decode()
    assert 'id="interest-search-input"' in html and 'autocomplete="off"' in html
    assert 'id="interest-search-history"' in html and 'id="clear-interest-search-history"' in html

def test_interest_delete_keeps_current_list_filter(client):
    item=InterestItem.objects.create(item_type="article",title="归档删除",is_archived=True)
    referer=f"http://testserver{reverse('interest_list')}?type=archived&view=cards"
    response=client.post(reverse("interest_delete",args=[item.pk]),HTTP_REFERER=referer)
    assert response.status_code==302 and response.url==f'{reverse("interest_list")}?type=archived&view=cards'

def test_interest_ajax_save_accepts_long_url(client):
    url="https://mp.weixin.qq.com/s?signature="+"a"*500
    response=client.post(reverse("interest_new"),{"item_type":"article","title":"长链接收藏","url":url,"channel_name":"微信公众号","tags_text":"","summary":"简介","is_archived":"on","action":"save"},HTTP_X_REQUESTED_WITH="XMLHttpRequest",HTTP_ACCEPT="application/json")
    item=InterestItem.objects.get(title="长链接收藏")
    assert response.status_code==200 and response.json()["ok"] and item.url==url and item.is_archived

def test_interest_save_without_ajax_header_returns_json_error(client):
    response=client.post(reverse("interest_new"),{"item_type":"article","title":"","url":"https://example.com","action":"save"},HTTP_ACCEPT="*/*")
    assert response.status_code==422 and response["Content-Type"].startswith("application/json")

def test_project_search_and_delete(client):
    keep=Project.objects.create(name="家庭整理",project_type="personal",goal="整理房间")
    remove=Project.objects.create(name="临时项目",project_type="work")
    response=client.get(reverse("project_list"),{"q":"整理"})
    assert "家庭整理" in response.content.decode() and "临时项目" not in response.content.decode()
    response=client.post(reverse("project_delete",args=[remove.pk]))
    assert response.status_code==302 and Project.objects.filter(pk=remove.pk).exists() is False and Project.objects.filter(pk=keep.pk).exists()

def test_project_archive_and_restore(client):
    project=Project.objects.create(name="归档测试",project_type="personal")
    response=client.post(reverse("project_archive",args=[project.pk]),{"action":"archive"})
    project.refresh_from_db(); assert response.status_code==302 and project.is_archived is True
    client.post(reverse("project_archive",args=[project.pk]),{"action":"restore"})
    project.refresh_from_db(); assert project.is_archived is False

@patch("projects.views.timezone.localdate",return_value=date(2030,7,10))
def test_project_timeline_resize_persists_and_updates_status(mock_date,client):
    project=Project.objects.create(name="进度分析",project_type="work")
    task=ProjectModule.objects.create(project=project,name="时间轴任务",start_date=date(2030,7,1),end_date=date(2030,7,8),status="in_progress")
    response=client.post(reverse("project_task_timeline_update",args=[task.pk]),data='{"end_date":"2030-07-12"}',content_type="application/json")
    task.refresh_from_db()
    assert response.status_code==200 and task.forecast_end_date==date(2030,7,12) and task.status=="in_progress"
    analysis=client.get(reverse("project_analysis_data")).json()
    saved=next(item for item in analysis["projects"] if item["id"]==project.pk)["tasks"][0]
    assert saved["forecast_end_date"]=="2030-07-12"

def test_project_analysis_recent_excludes_archived_and_limits_five(client):
    for index in range(6):
        Project.objects.create(name=f"项目{index}",project_type="work")
    Project.objects.create(name="归档项目",project_type="work",is_archived=True)
    payload=client.get(reverse("project_analysis_data")).json()
    assert len(payload["recent"])==5 and all(item["name"]!="归档项目" for item in payload["projects"])

def test_project_analysis_recent_uses_current_month(client):
    current=Project.objects.create(name="本月项目",project_type="work")
    old=Project.objects.create(name="上月项目",project_type="work")
    previous_month=timezone.localdate().replace(day=1)-timedelta(days=1)
    old_updated=timezone.make_aware(datetime.combine(previous_month,datetime.min.time()))
    Project.objects.filter(pk=old.pk).update(updated_at=old_updated)
    payload=client.get(reverse("project_analysis_data")).json()
    recent_ids={item["id"] for item in payload["recent"]}
    assert current.pk in recent_ids and old.pk not in recent_ids

def test_project_cost_rates_save_and_snapshot_totals(client):
    project=Project.objects.create(name="成本分析",project_type="work")
    response=client.post(reverse("project_cost_update",args=[project.pk]),data='{"unit":"CNY","rates":[{"level":"A","rate":1500,"planned_days":30,"actual_days":32},{"level":"S","rate":3000,"planned_days":8,"actual_days":10}]}',content_type="application/json")
    payload=response.json(); project.refresh_from_db()
    assert response.status_code==200 and payload["ok"] and project.cost_unit=="CNY"
    assert payload["cost"]["planned_days"]==38 and payload["cost"]["actual_days"]==42
    assert payload["cost"]["planned_cost"]==69000 and payload["cost"]["actual_cost"]==78000
    assert ProjectCostRate.objects.filter(project=project).count()==2
    analysis=client.get(reverse("project_analysis_data")).json()
    saved=next(item for item in analysis["projects"] if item["id"]==project.pk)
    assert saved["cost"]["rates"][0]["level"]=="A"

def test_project_cost_rates_reject_duplicate_level(client):
    project=Project.objects.create(name="重复费率",project_type="work")
    response=client.post(reverse("project_cost_update",args=[project.pk]),data='{"rates":[{"level":"A","rate":1},{"level":"a","rate":2}]}',content_type="application/json")
    assert response.status_code==422 and "重复" in response.json()["error"]

def test_project_cost_rates_reject_unsupported_currency(client):
    project=Project.objects.create(name="错误币种",project_type="work")
    response=client.post(reverse("project_cost_update",args=[project.pk]),data='{"unit":"EUR","rates":[]}',content_type="application/json")
    assert response.status_code==422 and "币种" in response.json()["error"]

def test_all_project_and_exam_tabs_include_archived_items(client):
    Project.objects.create(name="当前项目",project_type="work")
    Project.objects.create(name="归档项目",project_type="personal",is_archived=True)
    Exam.objects.create(name="当前考试",exam_type="职业")
    Exam.objects.create(name="归档考试",exam_type="职业",is_archived=True)
    project_html=client.get(reverse("project_list"),{"type":"active"}).content.decode()
    exam_html=client.get(reverse("exam_list"),{"type":"active"}).content.decode()
    assert "当前项目" in project_html and "归档项目" in project_html and "全部 <span>2</span>" in project_html
    assert "当前考试" in exam_html and "归档考试" in exam_html and "全部 <span>2</span>" in exam_html

def test_project_type_management_rules(client):
    system=ProjectType.objects.create(name="默认测试",slug="system-test",is_system=True)
    custom=ProjectType.objects.create(name="创业",slug="startup")
    project=Project.objects.create(name="创业项目",project_type=custom.slug,is_archived=True)
    assert client.post(reverse("project_type_delete",args=[system.pk])).status_code==403
    blocked=client.post(reverse("project_type_delete",args=[custom.pk]))
    assert blocked.status_code==409 and "1 个项目" in blocked.json()["error"]
    renamed=client.post(reverse("project_type_rename",args=[custom.pk]),{"name":"副业"})
    custom.refresh_from_db(); project.refresh_from_db()
    assert renamed.status_code==200 and custom.name=="副业" and custom.slug=="startup"
    assert project.project_type=="startup" and project.type_name=="副业"
    editor=client.get(reverse("project_edit",args=[project.pk])).content.decode()
    assert 'value="startup" selected' in editor and ">副业</option>" in editor
    project.delete()
    assert client.post(reverse("project_type_delete",args=[custom.pk])).json()["ok"] is True

@pytest.mark.parametrize("url_name",["dashboard","project_list","exam_list","interest_list","settings"])
def test_key_pages_load(client,url_name): assert client.get(reverse(url_name)).status_code==200
