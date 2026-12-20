from django.urls import path
from . import views
urlpatterns=[
 path("",views.exam_list,name="exam_list"),path("new/",views.exam_form,name="exam_new"),path("<int:pk>/",views.exam_detail,name="exam_detail"),path("<int:pk>/edit/",views.exam_form,name="exam_edit"),
 path("<int:pk>/delete/",views.exam_delete,name="exam_delete"),path("<int:pk>/archive/",views.exam_archive,name="exam_archive"),
 path("types/<int:pk>/rename/",views.exam_type_rename,name="exam_type_rename"),path("types/<int:pk>/delete/",views.exam_type_delete,name="exam_type_delete")]
