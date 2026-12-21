
from django.urls import path

from . import views

app_name = "reports"

urlpatterns = [
    path(
        "attendance/",
        views.attendance_dashboard,
        name="attendance_dashboard",
    ),
    path(
        "attendance/export/",
        views.attendance_csv,
        name="attendance_csv",
    ),
]
