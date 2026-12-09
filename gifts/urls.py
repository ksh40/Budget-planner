from django.urls import path
from . import views

app_name = "gifts"

urlpatterns = [
    path("", views.gift_list, name="list"),
    path("saved/", views.saved_gifts_page, name="saved"),
    path("bookmark/", views.toggle_bookmark, name="bookmark"),
]
