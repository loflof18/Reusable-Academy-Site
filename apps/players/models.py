from django.conf import settings
from django.db import models
from django.core.exceptions import ValidationError


class Player(models.Model):
    GENDER_CHOICES = [
        ("male", "Male"),
        ("female", "Female"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="player_profile",
    )

    first_name = models.CharField(max_length=100)
    middle_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100)

    date_of_birth = models.DateField()
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)

    photo = models.ImageField(
        upload_to="players/photos/",
        blank=True,
        null=True,
    )

    nationality = models.CharField(max_length=100, default="Kenyan")
    biography = models.TextField(blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["first_name", "last_name"]

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Guardian(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="guardian_profile",
    )

    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)

    phone_number = models.CharField(max_length=20)
    alternative_phone = models.CharField(max_length=20, blank=True)

    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["first_name", "last_name"]

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

class GuardianRelationship(models.Model):
    RELATIONSHIP_CHOICES = [
        ("father", "Father"),
        ("mother", "Mother"),
        ("legal_guardian", "Legal Guardian"),
        ("grandparent", "Grandparent"),
        ("sibling", "Sibling"),
        ("other", "Other"),
    ]

    player = models.ForeignKey(
        Player,
        on_delete=models.CASCADE,
        related_name="guardian_relationships",
    )

    guardian = models.ForeignKey(
        Guardian,
        on_delete=models.CASCADE,
        related_name="player_relationships",
    )

    relationship = models.CharField(
        max_length=20,
        choices=RELATIONSHIP_CHOICES,
    )

    is_primary = models.BooleanField(default=False)
    is_emergency_contact = models.BooleanField(default=False)
    can_pick_up = models.BooleanField(default=False)
    receives_notifications = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_primary", "guardian__first_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["player", "guardian"],
                name="unique_player_guardian",
            )
        ]
    def clean(self):
     if self.is_primary and self.player_id:
        existing_primary = GuardianRelationship.objects.filter(
            player_id=self.player_id,
            is_primary=True,
        ).exclude(pk=self.pk)

        if existing_primary.exists():
            raise ValidationError(
                "A player can only have one primary guardian."
            )

    def __str__(self):
        return (
            f"{self.guardian} - {self.player} "
            f"({self.get_relationship_display()})"
        )   
class PlayerRegistration(models.Model):

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        UNDER_REVIEW = "under_review", "Under Review"
        APPROVED = "approved", "Approved"
        WAITLISTED="waitlisted", "Waitlisted"
        REJECTED = "rejected", "Rejected"
        WITHDRAWN = "withdrawn", "Withdrawn"

    class RegistrationMethod(models.TextChoices):
        ONLINE = "online", "Online"
        ADMIN = "admin", "Admin Created"

    player = models.ForeignKey(
        Player,
        on_delete=models.PROTECT,
        related_name="registrations",
    )

    season = models.ForeignKey(
        "core.Season",
        on_delete=models.PROTECT,
        related_name="player_registrations",
    )

    age_group = models.ForeignKey(
        "core.AgeGroup",
        on_delete=models.PROTECT,
        related_name="player_registrations",
    )

    registration_date = models.DateField(auto_now_add=True)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )

    registration_method = models.CharField(
        max_length=10,
        choices=RegistrationMethod.choices,
    )

    registered_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_player_registrations",
    )

    reviewed_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_player_registrations",
    )

    reviewed_at = models.DateTimeField(null=True, blank=True)

    guardian_consent = models.BooleanField(default=False)
    photo_consent = models.BooleanField(default=False)
    public_profile_consent = models.BooleanField(
         default=False,
         help_text=(
            "Guardian permission to display the player's name, "
            "team and age group on the public academy website."
        ),
    )
        # Medical information
    medical_conditions = models.TextField(blank=True)
    allergies = models.TextField(blank=True)
    medications = models.TextField(blank=True)

    # Emergency contact information
    emergency_contact_name = models.CharField(
        max_length=150,
        blank=True,
    )

    emergency_contact_phone = models.CharField(
        max_length=20,
        blank=True,
    )

    emergency_contact_relationship = models.CharField(
        max_length=50,
        blank=True,
    )

    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-registration_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["player", "season"],
                name="unique_player_season_registration",
            )
        ]
    
    def clean(self):
        if self.player_id and self.age_group_id:
            from datetime import date

            reference_date = (
                self.season.start_date
                if self.season_id
                else date.today()
            )

            date_of_birth = self.player.date_of_birth

            age = (
                reference_date.year
                - date_of_birth.year
                - (
                    (reference_date.month, reference_date.day)
                    < (date_of_birth.month, date_of_birth.day)
                )
            )

            if not (
                self.age_group.min_age
                <= age
                <= self.age_group.max_age
            ):
                raise ValidationError(
                    f"This player is {age} years old on "
                    f"the season start date and does not "
                    f"qualify for {self.age_group.name}."
                )

        if (
            self.registration_method == self.RegistrationMethod.ONLINE
            and not self.guardian_consent
        ):
            raise ValidationError(
                "Guardian consent is required for online registration."
            )

        if self.status in [
            self.Status.APPROVED,
            self.Status.WAITLISTED,
            self.Status.REJECTED,
        ]:
            if not self.reviewed_by_id:
                raise ValidationError(
                    "A reviewed registration must identify the reviewer."
                )

            if not self.reviewed_at:
                raise ValidationError(
                    "A reviewed registration must have a review date."
                )

    def __str__(self):
        return f"{self.player} - {self.season}"

class TeamAssignment(models.Model):

    registration = models.ForeignKey(
        PlayerRegistration,
        on_delete=models.PROTECT,
        related_name="team_assignments",
    )

    team = models.ForeignKey(
        "core.Team",
        on_delete=models.PROTECT,
        related_name="player_assignments",
    )

    assigned_date = models.DateField(auto_now_add=True)
    end_date = models.DateField(null=True, blank=True)

    is_active = models.BooleanField(default=True)

    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-assigned_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["registration"],
                condition=models.Q(is_active=True),
                name="unique_active_team_assignment",
            )
        ]

    def clean(self):
     super().clean()

     if self.registration_id and self.team_id:

        # Rule 1: Registration must be approved
        if self.registration.status != PlayerRegistration.Status.APPROVED:
            raise ValidationError(
                "Only players with approved registrations "
                "can be assigned to a team."
            )

        # Rule 2: Team and registration must belong to the same season
        if self.team.season_id != self.registration.season_id:
            raise ValidationError(
                "The team must belong to the same season "
                "as the player's registration."
            )

        # Rule 3: Prevent multiple active assignments
        existing_assignment = TeamAssignment.objects.filter(
            registration_id=self.registration_id,
            is_active=True,
        ).exclude(pk=self.pk)

        if self.is_active and existing_assignment.exists():
            raise ValidationError(
                "This player already has an active team assignment."
            )

    # Rule 4: Validate assignment dates
     if self.end_date and self.end_date < self.assigned_date:
        raise ValidationError(
            "The assignment end date cannot be before "
            "the assignment date."
        )
    def __str__(self):
        return f"{self.registration.player} - {self.team}"