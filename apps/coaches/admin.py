
from django.contrib import admin

from .models import CoachProfile, CoachTeamAssignment


@admin.register(CoachProfile)
class CoachProfileAdmin(admin.ModelAdmin):
    list_display = (
        "get_full_name",
        "get_email",
        "specialization",
        "experience_years",
        "date_joined",
        "is_active",
    )

    list_filter = (
        "is_active",
        "specialization",
    )

    search_fields = (
        "user__first_name",
        "user__last_name",
        "user__email",
        "user__phone_number",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    @admin.display(description="Coach Name")
    def get_full_name(self, obj):
        return obj.user.get_full_name()

    @admin.display(description="Email")
    def get_email(self, obj):
        return obj.user.email


@admin.register(CoachTeamAssignment)
class CoachTeamAssignmentAdmin(admin.ModelAdmin):
    list_display = (
        "coach",
        "team",
        "role",
        "start_date",
        "end_date",
        "is_active",
    )

    list_filter = (
        "role",
        "is_active",
        "team__season",
        "team__age_group",
    )

    search_fields = (
        "coach__user__first_name",
        "coach__user__last_name",
        "team__name",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )
