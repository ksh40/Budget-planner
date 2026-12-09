from django.urls import path

from . import views

app_name = "emailsetup"

urlpatterns = [
    path("", views.manage, name="manage"),
    path("confirm/<str:token>/", views.confirm, name="confirm"),
    path("reset/", views.reset_request, name="reset_request"),
    path("reset/<uidb64>/<token>/", views.reset_confirm, name="reset_confirm"),
    path("google/", views.google_login, name="google_login"),
]
