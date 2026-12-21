
from django.contrib import admin

from .models import TrainingAttendance, TrainingSession


@admin.register(TrainingSession)
class TrainingSessionAdmin(admin.ModelAdmin):

    list_display = (
        "title",
        "team",
        "coach",
        "session_date",
        "start_time",
        "end_time",
        "status",
    )

    list_filter = (
        "status",
        "session_date",
        "team__season",
        "team__age_group",
    )

    search_fields = (
        "title",
        "team__name",
        "coach__user__first_name",
        "coach__user__last_name",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    date_hierarchy = "session_date"


@admin.register(TrainingAttendance)
class TrainingAttendanceAdmin(admin.ModelAdmin):

    list_display = (
        "get_player",
        "session",
        "get_team",
        "status",
        "recorded_by",
        "updated_at",
    )

    list_filter = (
        "status",
        "session__session_date",
        "session__team",
    )

    search_fields = (
        "team_assignment__registration__player__first_name",
        "team_assignment__registration__player__last_name",
        "session__title",
        "session__team__name",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    @admin.display(description="Player")
    def get_player(self, obj):
        return obj.team_assignment.registration.player

    @admin.display(description="Team")
    def get_team(self, obj):
        return obj.session.team
