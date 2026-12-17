from django.contrib import admin, messages
from .services import approve_registration

from .models import (
    Player,
    Guardian,
    GuardianRelationship,
    PlayerRegistration,
    TeamAssignment,
)
from .forms import (
    GuardianRelationshipForm,
    PlayerRegistrationForm,
    TeamAssignmentForm,
)


@admin.register(Player)
class PlayerAdmin(admin.ModelAdmin):
    list_display = (
        "first_name",
        "last_name",
        "date_of_birth",
        "gender",
        "is_active",
    )

    list_filter = ("gender", "is_active")
    search_fields = ("first_name", "last_name")
    ordering = ("first_name", "last_name")


@admin.register(Guardian)
class GuardianAdmin(admin.ModelAdmin):
    list_display = (
        "first_name",
        "last_name",
        "phone_number",
        "email",
    )

    search_fields = (
        "first_name",
        "last_name",
        "phone_number",
        "email",
    )


@admin.register(GuardianRelationship)
class GuardianRelationshipAdmin(admin.ModelAdmin):
    form = GuardianRelationshipForm
    list_display = (
        "player",
        "guardian",
        "relationship",
        "is_primary",
        "is_emergency_contact",
        "can_pick_up",
    )

    list_filter = (
        "relationship",
        "is_primary",
        "is_emergency_contact",
        "can_pick_up",
    )

    search_fields = (
        "player__first_name",
        "player__last_name",
        "guardian__first_name",
        "guardian__last_name",
    )

@admin.action(description="Approve selected registrations")
def approve_selected_registrations(modeladmin, request, queryset):

    approved_count = 0

    for registration in queryset:
        try:
            approve_registration(
                registration=registration,
                reviewer=request.user,
            )
            approved_count += 1

        except Exception as error:
            modeladmin.message_user(
                request,
                f"{registration}: {error}",
                level=messages.ERROR,
            )

    if approved_count:
        modeladmin.message_user(
            request,
            f"{approved_count} registration(s) approved successfully.",
            level=messages.SUCCESS,
        )

@admin.register(PlayerRegistration)
class PlayerRegistrationAdmin(admin.ModelAdmin):
    form = PlayerRegistrationForm
    list_display = (
        "player",
        "season",
        "age_group",
        "status",
        "registration_method",
        "registration_date",
    )

    list_filter = (
        "status",
        "registration_method",
        "season",
        "age_group",
    )

    search_fields = (
        "player__first_name",
        "player__last_name",
    )
    actions = [approve_selected_registrations]

    readonly_fields = (
        "registration_date",
        "created_at",
        "updated_at",
        "reviewed_by",
        "reviewed_at",
        

    )


@admin.register(TeamAssignment)
class TeamAssignmentAdmin(admin.ModelAdmin):
    form = TeamAssignmentForm
    list_display = (
        "registration",
        "team",
        "assigned_date",
        "end_date",
        "is_active",
    )

    list_filter = (
        "team",
        "is_active",
    )

    search_fields = (
        "registration__player__first_name",
        "registration__player__last_name",
        "team__name",
    )

    readonly_fields = ("assigned_date",)