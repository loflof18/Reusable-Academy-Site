from django.urls import path

from . import views

app_name = "public_content"

urlpatterns = [
    path("news/", views.news_list, name="news_list"),
    path("news/<slug:slug>/", views.news_detail, name="news_detail"),

    path("fixtures/", views.match_list, name="match_list"),
    path("fixtures/<int:pk>/", views.match_detail, name="match_detail"),

    path("events/", views.event_list, name="event_list"),
    path("events/<slug:slug>/", views.event_detail, name="event_detail"),
    path("events/<slug:slug>/register/", views.event_register, name="event_register"),
    path("contact/", views.contact, name="contact"),
    path("gallery/", views.gallery_list, name="gallery_list"),
    path("gallery/<slug:slug>/", views.gallery_detail, name="gallery_detail"),
]
