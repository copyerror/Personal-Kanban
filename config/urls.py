from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "工作室管理"
admin.site.site_title = "工作室管理"
admin.site.index_title = "站点管理"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
    path("projects/", include("projects.urls")),
    path("exams/", include("exams.urls")),
    path("interests/", include("interests.urls")),
]
