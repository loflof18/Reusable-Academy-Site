
from django.urls import path

from . import views

app_name = "coach_portal"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("teams/", views.my_teams, name="my_teams"),
    path("teams/<int:team_id>/", views.team_detail, name="team_detail"),
]
