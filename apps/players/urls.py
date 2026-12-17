
from django.urls import path
from . import views

app_name = "players"

urlpatterns = [
    path("", views.player_directory, name="directory"),
    path("<int:player_id>/", views.player_detail, name="detail"),
]
