from django.urls import path
from . import views
urlpatterns = [
    path("", views.project_list, name="project_list"), path("new/", views.project_form, name="project_new"),
    path("<int:pk>/", views.project_detail, name="project_detail"), path("<int:pk>/edit/", views.project_form, name="project_edit"),
    path("<int:pk>/delete/", views.project_delete, name="project_delete"),
    path("<int:pk>/archive/", views.project_archive, name="project_archive"),
    path("tasks/<int:pk>/timeline/", views.project_task_timeline_update, name="project_task_timeline_update"),
    path("analysis/data/", views.project_analysis_data, name="project_analysis_data"),
    path("<int:pk>/cost/", views.project_cost_update, name="project_cost_update"),
    path("types/<int:pk>/rename/", views.project_type_rename, name="project_type_rename"),
    path("types/<int:pk>/delete/", views.project_type_delete, name="project_type_delete"),
]
