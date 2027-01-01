from django.contrib import admin
from django.urls import path, include, re_path
from django.views.static import serve
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render
from core.views import home_view as evently_home_view
from django.contrib.sitemaps.views import sitemap
from .sitemaps import StaticViewSitemap
from wangapi.share_views import share_post_view
from plan import views as plan_views
from plan.views import manifest_view, service_worker_view
from wangapi import stats

urlpatterns = [
    #Evently
    path('helter/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('events/', include('events.urls')),
    path('search/', include('search.urls')),
    path('feedback/', include('feedback.urls')),
    path('flagging/', include('flagging.urls')),
    path('analytics/', include('analytics.urls')),
    #Budget
    path('plan/', include('plan.urls')),
    path('food/', include('food.urls')),
    path('activities/', include('activities.urls')),
    path('eventful/', include('eventful.urls')),
    path('punguza/', include('punguza.urls')),
    path('students/', include('students.urls')),
    path('wangapi/', include('wangapi.urls')),
    path('notifications/', include('notifications.urls')),
    path('privacy/', plan_views.privacy_policy, name='privacy_policy'),
    path('recipes/', include('recipes.urls')),
    path('thrift/', include('thrift.urls')),
    path('december/', include('december.urls')),
    path("gifts/", include("gifts.urls")),
    path('email/', include('emailsetup.urls')),
    path('manifest.webmanifest', manifest_view),
    path('sw.js', service_worker_view),
    path('ads.txt', plan_views.ads_txt_view),
    path("track/", stats.track, name="track"),

    path(
    "sitemap.xml",
    sitemap,
    {"sitemaps": {"static": StaticViewSitemap}},
    name="django.contrib.sitemaps.views.sitemap",
    ),

    path(
    'share/<str:mode>/<str:post_type>/<int:pk>/',
    share_post_view,
    name='share_post',
    ),

    path('evently/', evently_home_view, name='home'),   
    path('', include('plan.urls')), 

    re_path(r'^media/(?P<path>(?:food_items|activities|eventful|punguza|students|event_banners|profiles)/.*)$',
        serve, {'document_root': settings.MEDIA_ROOT}),
] 
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)