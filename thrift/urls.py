from django.urls import path

from . import views, bulk

app_name = "thrift"

urlpatterns = [
    path("", views.thrift_list, name="list"),
    path("new/", views.thrift_create, name="create"),
    path("<int:pk>/edit/", views.thrift_edit, name="edit"),
    path("<int:pk>/delete/", views.thrift_delete, name="delete"),
    path("<int:pk>/report/", views.thrift_report, name="report"),
    path("bulk/", bulk.thrift_bulk, name="bulk"),
]
