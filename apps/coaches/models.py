
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from apps.core.models import Team


class CoachProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="coach_profile",
    )

    biography = models.TextField(blank=True)

    photo = models.ImageField(
        upload_to="coaches/photos/",
        blank=True,
        null=True,
    )

    qualifications = models.TextField(
        blank=True,
        help_text="Coaching certificates, licenses and academic qualifications.",
    )

    experience_years = models.PositiveIntegerField(default=0)

    specialization = models.CharField(
        max_length=150,
        blank=True,
        help_text="Example: Goalkeeping, Youth Development, Fitness.",
    )

    date_joined = models.DateField()

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["user__first_name", "user__last_name"]

    def clean(self):
        super().clean()

        if self.user and self.user.role != "coach":
            raise ValidationError({
                "user": "The selected user must have the Coach role."
            })

    def __str__(self):
        return f"{self.user.get_full_name()} - Coach"


class CoachTeamAssignment(models.Model):

    class Role(models.TextChoices):
        HEAD_COACH = "head_coach", "Head Coach"
        ASSISTANT_COACH = "assistant_coach", "Assistant Coach"
        GOALKEEPING_COACH = "goalkeeping_coach", "Goalkeeping Coach"
        FITNESS_COACH = "fitness_coach", "Fitness Coach"

    coach = models.ForeignKey(
        CoachProfile,
        on_delete=models.PROTECT,
        related_name="team_assignments",
    )

    team = models.ForeignKey(
        Team,
        on_delete=models.PROTECT,
        related_name="coach_assignments",
    )

    role = models.CharField(
        max_length=30,
        choices=Role.choices,
        default=Role.ASSISTANT_COACH,
    )

    start_date = models.DateField()
    end_date = models.DateField(blank=True, null=True)

    is_active = models.BooleanField(default=True)

    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["team__name", "role"]
        constraints = [
            models.UniqueConstraint(
                fields=["coach", "team"],
                condition=Q(is_active=True),
                name="unique_active_coach_team_assignment",
            ),
            models.UniqueConstraint(
                fields=["team"],
                condition=Q(
                    is_active=True,
                    role="head_coach",
                ),
                name="unique_active_head_coach_per_team",
            ),
        ]

    def clean(self):
        super().clean()

        if self.coach and not self.coach.is_active:
            raise ValidationError({
                "coach": "An inactive coach cannot be assigned to a team."
            })

        if self.team and not self.team.is_active:
            raise ValidationError({
                "team": "A coach cannot be assigned to an inactive team."
            })

        if self.start_date and self.end_date:
            if self.end_date < self.start_date:
                raise ValidationError({
                    "end_date": "End date cannot be earlier than start date."
                })

        if self.is_active and self.end_date:
            raise ValidationError({
                "end_date": "An active assignment cannot have an end date."
            })

    def __str__(self):
        return f"{self.coach} - {self.team} ({self.get_role_display()})"
