from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import PlayerRegistration, TeamAssignment


@transaction.atomic
def approve_registration(registration, reviewer):
    """
    Approve a player's registration and record
    the administrator responsible for the decision.
    """

    if registration.status != PlayerRegistration.Status.PENDING:
        raise ValidationError(
            "Only pending registrations can be approved."
        )

    registration.status = PlayerRegistration.Status.APPROVED
    registration.reviewed_by = reviewer
    registration.reviewed_at = timezone.now()

    registration.full_clean()
    registration.save()

    return registration

@transaction.atomic
def assign_player_to_team(registration, team):
    """
    Assign an approved player registration to a team.
    """

    assignment = TeamAssignment(
        registration=registration,
        team=team,
        is_active=True,
    )

    assignment.full_clean()
    assignment.save()

    return assignment

@transaction.atomic
def end_team_assignment(assignment):
    """
    End an active team assignment.
    """

    if not assignment.is_active:
        raise ValidationError(
            "This team assignment is already inactive."
        )

    assignment.is_active = False
    assignment.end_date = timezone.localdate()

    assignment.full_clean()
    assignment.save()

    return assignment