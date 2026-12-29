
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

from apps.core.models import Team
from apps.players.models import Player


class NewsCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "News categories"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class NewsArticle(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"

    category = models.ForeignKey(
        NewsCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="articles",
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    excerpt = models.CharField(max_length=300, blank=True)
    content = models.TextField()
    featured_image = models.ImageField(
        upload_to="news/",
        blank=True,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    published_at = models.DateTimeField(null=True, blank=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="news_articles",
    )
    seo_title = models.CharField(max_length=200, blank=True)
    meta_description = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-published_at", "-created_at"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)

        if self.status == self.Status.PUBLISHED and not self.published_at:
            self.published_at = timezone.now()

        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class Match(models.Model):
    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        COMPLETED = "completed", "Completed"
        POSTPONED = "postponed", "Postponed"
        CANCELLED = "cancelled", "Cancelled"

    class VenueType(models.TextChoices):
        HOME = "home", "Home"
        AWAY = "away", "Away"

    team = models.ForeignKey(
        Team,
        on_delete=models.PROTECT,
        related_name="matches",
    )
    opponent = models.CharField(max_length=150)
    competition = models.CharField(max_length=150, blank=True)
    match_date = models.DateTimeField()
    venue = models.CharField(max_length=200, blank=True)
    venue_type = models.CharField(
        max_length=10,
        choices=VenueType.choices,
        default=VenueType.HOME,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SCHEDULED,
    )
    goals_for = models.PositiveSmallIntegerField(null=True, blank=True)
    goals_against = models.PositiveSmallIntegerField(null=True, blank=True)
    goal_scorers = models.TextField(
        blank=True,
        help_text="Record scorer names and goal minutes.",
    )
    match_report = models.TextField(blank=True)
    featured_image = models.ImageField(
        upload_to="matches/",
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-match_date"]
        indexes = [
            models.Index(fields=["status", "match_date"]),
        ]

    def clean(self):
        super().clean()

        if self.status == self.Status.COMPLETED:
            if self.goals_for is None or self.goals_against is None:
                raise ValidationError(
                    "Enter both scores for a completed match."
                )

    def __str__(self):
        return f"{self.team.name} vs {self.opponent}"


class AcademyEvent(models.Model):
    class EventType(models.TextChoices):
        TRIAL = "trial", "Player Trials"
        CAMP = "camp", "Training Camp"
        TOURNAMENT = "tournament", "Tournament"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        CANCELLED = "cancelled", "Cancelled"
        COMPLETED = "completed", "Completed"

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    event_type = models.CharField(
        max_length=20,
        choices=EventType.choices,
        default=EventType.OTHER,
    )
    summary = models.CharField(max_length=300, blank=True)
    description = models.TextField()
    featured_image = models.ImageField(
        upload_to="events/",
        blank=True,
    )
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    venue = models.CharField(max_length=200)
    capacity = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Leave blank for unlimited capacity.",
    )
    fee_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    fee_currency = models.CharField(max_length=3, default="KES")
    registration_opens = models.DateTimeField(null=True, blank=True)
    registration_closes = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["start_date"]

    def clean(self):
        super().clean()
        errors = {}

        if self.end_date and self.start_date:
            if self.end_date < self.start_date:
                errors["end_date"] = "End date cannot be before start date."

        if self.registration_opens and self.registration_closes:
            if self.registration_closes < self.registration_opens:
                errors["registration_closes"] = (
                    "Registration cannot close before it opens."
                )

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    @property
    def registration_is_open(self):
        now = timezone.now()

        if self.status != self.Status.PUBLISHED:
            return False

        if self.registration_opens and now < self.registration_opens:
            return False

        if self.registration_closes and now > self.registration_closes:
            return False

        return True

    @property
    def registered_count(self):
        return self.registrations.filter(
            status__in=[
                EventRegistration.Status.PENDING,
                EventRegistration.Status.CONFIRMED,
            ]
        ).count()

    @property
    def available_spaces(self):
        if self.capacity is None:
            return None
        return max(0, self.capacity - self.registered_count)

    def __str__(self):
        return self.title


class EventRegistration(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        WAITLISTED = "waitlisted", "Waitlisted"
        CANCELLED = "cancelled", "Cancelled"

    event = models.ForeignKey(
        AcademyEvent,
        on_delete=models.CASCADE,
        related_name="registrations",
    )
    player = models.ForeignKey(
        Player,
        on_delete=models.PROTECT,
        related_name="event_registrations",
    )
    registered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="event_registrations",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    notes = models.TextField(blank=True)
    registered_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-registered_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["event", "player"],
                name="unique_player_event_registration",
            )
        ]

    def __str__(self):
        return f"{self.player} - {self.event}"
class ContactEnquiry(models.Model):

    class Status(models.TextChoices):
        NEW = "new", "New"
        IN_PROGRESS = "in_progress", "In Progress"
        RESOLVED = "resolved", "Resolved"

    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True)
    subject = models.CharField(max_length=200)
    message = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Contact enquiry"
        verbose_name_plural = "Contact enquiries"

    def __str__(self):
        return f"{self.full_name} - {self.subject}"
class GalleryAlbum(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField(blank=True)

    cover_image = models.ImageField(
        upload_to="gallery/albums/",
        blank=True,
    )

    is_published = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order", "-created_at"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class GalleryPhoto(models.Model):
    album = models.ForeignKey(
        GalleryAlbum,
        on_delete=models.CASCADE,
        related_name="photos",
    )

    image = models.ImageField(upload_to="gallery/photos/")
    caption = models.CharField(max_length=200, blank=True)

    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["display_order", "-uploaded_at"]

    def __str__(self):
        return f"{self.album.title} - {self.caption or 'Photo'}"


class PartnerSponsor(models.Model):

    class Category(models.TextChoices):
        PARTNER = "partner", "Partner"
        SPONSOR = "sponsor", "Sponsor"

    name = models.CharField(max_length=150)
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.PARTNER,
    )
    logo = models.ImageField(upload_to="partners/")
    website_url = models.URLField(blank=True)
    description = models.CharField(max_length=300, blank=True)

    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order", "name"]
        verbose_name = "Partner or Sponsor"
        verbose_name_plural = "Partners and Sponsors"

    def __str__(self):
        return self.name
