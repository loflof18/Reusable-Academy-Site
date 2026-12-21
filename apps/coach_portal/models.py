from django.core.exceptions import ValidationError
from django.db import models
from django.conf import settings

from apps.coaches.models import CoachProfile
from apps.core.models import Team


class TrainingSession(models.Model):

    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    team = models.ForeignKey(
        Team,
        on_delete=models.PROTECT,
        related_name="training_sessions",
    )

    coach = models.ForeignKey(
        CoachProfile,
        on_delete=models.PROTECT,
        related_name="training_sessions",
    )

    title = models.CharField(max_length=150)
    session_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    venue = models.CharField(max_length=150, blank=True)
    objectives = models.TextField(blank=True)
    notes = models.TextField(blank=True)

    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.SCHEDULED,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-session_date", "-start_time"]

    def clean(self):
        super().clean()

        if self.start_time and self.end_time:
            if self.end_time <= self.start_time:
                raise ValidationError({
                    "end_time": "End time must be later than start time."
                })

    def __str__(self):
        return f"{self.title} - {self.team} ({self.session_date})"

class TrainingAttendance(models.Model):

    class Status(models.TextChoices):
        PRESENT = "present", "Present"
        ABSENT = "absent", "Absent"
        LATE = "late", "Late"
        EXCUSED = "excused", "Excused"

    session = models.ForeignKey(
        TrainingSession,
        on_delete=models.PROTECT,
        related_name="attendance_records",
    )

    team_assignment = models.ForeignKey(
        "players.TeamAssignment",
        on_delete=models.PROTECT,
        related_name="training_attendance",
    )

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PRESENT,
    )

    notes = models.TextField(blank=True)

    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recorded_training_attendance",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["team_assignment__registration__player__first_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["session", "team_assignment"],
                name="unique_player_attendance_per_session",
            )
        ]

    def clean(self):
        super().clean()

        if self.session_id and self.team_assignment_id:
            assignment = self.team_assignment
            registration = assignment.registration

            if assignment.team_id != self.session.team_id:
                raise ValidationError(
                    "The player must belong to the session's team."
                )

            if registration.season_id != self.session.team.season_id:
                raise ValidationError(
                    "The player's registration must belong to "
                    "the team's season."
                )

            if registration.status != "approved":
                raise ValidationError(
                    "Only players with approved registrations "
                    "can have attendance recorded."
                )

    def __str__(self):
        return (
            f"{self.team_assignment.registration.player} - "
            f"{self.session.title} - {self.get_status_display()}"
        )
