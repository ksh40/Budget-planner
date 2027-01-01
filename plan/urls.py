from django.urls import path
from . import views, massposting, checks, editing, banner, feeds, billing, post_stats, homemode
from django.views.generic import RedirectView

urlpatterns = [
    path('', views.home_view, name = 'homeplan'),
    path('about/', views.about_view, name='about'),
    path('guides/', views.guide_list, name='guides'),
    path('guides/<slug:slug>/', views.guide_detail, name='guide_detail'),
    path("packages/", views.packages, name="packages"),
    path("packages/book/", views.book_integration, name="book_integration"),
    path("mass-post/", massposting.mass_post, name="mass_post"),
    path("business/<str:username>/",RedirectView.as_view(pattern_name="wangapi_user"), name="business"),
    path("post/", massposting.post_one, name="post_one"),
    path("featured/", views.featured, name="featured"),
    path("payment-check/", checks.payment_check, name="payment_check"),
    path("my/<str:section>/<int:pk>/edit/", editing.edit_post, name="edit_post"),
    path("my/<str:section>/<int:pk>/delete/", editing.delete_post, name="delete_post"),
    path("feed/", views.feed, name="feed"),
    path("banner/pick/", banner.pick_banner, name="pick_banner"),
    path("feeds/<int:pk>/", feeds.feed_preview, name="feed_preview"),
    path("integration/", views.integration, name="integration"),
    path("out/<int:feed_pk>/<str:product>/", billing.out, name="out"),
    path("bills/", billing.bill_pay, name="bill_pay"),
    path("seen/", post_stats.seen, name="seen"),
    path("featured/mode/", homemode.mode_edit, name="mode_edit"),
    path("m/<str:username>/", homemode.mode_page, name="mode_page"),
]