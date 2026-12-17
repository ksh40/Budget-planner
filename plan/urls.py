from django.urls import path
from . import views
urlpatterns = [
    path('', views.home_view, name = 'homeplan'),
    path('about/', views.about_view, name='about'),
    path('guides/', views.guide_list, name='guides'),
    path('guides/<slug:slug>/', views.guide_detail, name='guide_detail'),
]