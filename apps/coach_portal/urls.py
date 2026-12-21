from django.urls import path

from . import views

app_name = "coach_portal"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("teams/", views.my_teams, name="my_teams"),
    path("teams/<int:team_id>/", views.team_detail, name="team_detail"),

    path(
        "teams/<int:team_id>/players/<int:player_id>/",
        views.player_detail,
        name="player_detail",
    ),

    path(
        "teams/<int:team_id>/training/",
        views.training_sessions,
        name="training_sessions",
    ),

    path(
        "teams/<int:team_id>/training/create/",
        views.training_session_create,
        name="training_session_create",
    ),

    path(
        "teams/<int:team_id>/training/<int:session_id>/",
        views.training_session_detail,
        name="training_session_detail",
    ),

    path(
    "teams/<int:team_id>/training/<int:session_id>/attendance/",
    views.training_attendance,
    name="training_attendance",
),

    path(
        "teams/<int:team_id>/training/<int:session_id>/edit/",
        views.training_session_update,
        name="training_session_update",
    ),
]
