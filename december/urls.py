from django.urls import path

from . import views

urlpatterns = [
    path("", views.december_home_view, name="december_home"),
]
