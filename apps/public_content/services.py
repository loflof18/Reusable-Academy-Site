from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.players.models import GuardianRelationship

from .models import AcademyEvent, EventRegistration


@transaction.atomic
def register_player_for_event(*, event, player, guardian, user, notes=""):
    """
    Register a guardian's child for an academy event.

    Pending registrations reserve available spaces.
    Registrations made after capacity is reached are waitlisted.
    """

    # Lock the event row to coordinate simultaneous bookings
    # on databases that support select_for_update().
    locked_event = (
        AcademyEvent.objects
        .select_for_update()
        .get(pk=event.pk)
    )

    if not locked_event.registration_is_open:
        raise ValidationError(
            "Registration for this event is currently closed."
        )

    # Confirm that this guardian is linked to the selected player.
    relationship_exists = GuardianRelationship.objects.filter(
        guardian=guardian,
        player=player,
    ).exists()

    if not relationship_exists:
        raise ValidationError(
            "You can only register a child linked to your guardian account."
        )

    # Prevent duplicate registrations.
    if EventRegistration.objects.filter(
        event=locked_event,
        player=player,
    ).exists():
        raise ValidationError(
            "This child already has a registration for this event."
        )

    occupied_spaces = locked_event.registrations.filter(
        status__in=[
            EventRegistration.Status.PENDING,
            EventRegistration.Status.CONFIRMED,
        ]
    ).count()

    if (
        locked_event.capacity is None
        or occupied_spaces < locked_event.capacity
    ):
        registration_status = EventRegistration.Status.PENDING
    else:
        registration_status = EventRegistration.Status.WAITLISTED

    registration = EventRegistration.objects.create(
        event=locked_event,
        player=player,
        registered_by=user,
        status=registration_status,
        notes=notes,
    )

    return registration