
from django.db import models


class SiteSettings(models.Model):
    """
    Stores academy-specific website identity and configuration.
    One record is maintained for each academy deployment.
    """

    academy_name = models.CharField(
        max_length=150,
        default="Football Academy",
    )

    tagline = models.CharField(
        max_length=255,
        blank=True,
    )

    logo = models.ImageField(
        upload_to="branding/",
        blank=True,
        null=True,
    )

    favicon = models.ImageField(
        upload_to="branding/",
        blank=True,
        null=True,
    )

    primary_color = models.CharField(
        max_length=7,
        default="#022648",
    )

    secondary_color = models.CharField(
        max_length=7,
        default="#61c612",
    )

    contact_email = models.EmailField(
        blank=True,
    )

    contact_phone = models.CharField(
        max_length=30,
        blank=True,
    )

    physical_address = models.TextField(
        blank=True,
    )

    website = models.URLField(
        blank=True,
    )

    facebook_url = models.URLField(
        blank=True,
    )

    instagram_url = models.URLField(
        blank=True,
    )

    youtube_url = models.URLField(
        blank=True,
    )

    enable_news = models.BooleanField(default=True)
    enable_gallery = models.BooleanField(default=True)
    enable_events = models.BooleanField(default=True)
    enable_player_portal = models.BooleanField(default=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Academy Settings"
        verbose_name_plural = "Academy Settings"

    def __str__(self):
        return self.academy_name

    def save(self, *args, **kwargs):
        if not self.pk and SiteSettings.objects.exists():
            raise ValueError(
                "Only one SiteSettings record is allowed per deployment."
            )

        return super().save(*args, **kwargs)


class AcademyStatistic(models.Model):
    label = models.CharField(
        max_length=100,
        help_text="Example: Players Trained",
    )

    value = models.CharField(
        max_length=30,
        help_text="Example: 250+",
    )

    display_order = models.PositiveIntegerField(default=0)

    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["display_order", "id"]
        verbose_name = "Academy Statistic"
        verbose_name_plural = "Academy Statistics"

    def __str__(self):
        return f"{self.label}: {self.value}"


class AcademyProfile(models.Model):
    heading = models.CharField(
        max_length=200,
        default="About Our Academy",
    )

    introduction = models.TextField(
        help_text="Short introduction displayed on the homepage."
    )

    about_text = models.TextField(
        blank=True,
        help_text="Full academy description for the About page."
    )
    history = models.TextField(
    blank=True,
    help_text="The history and background of the academy.",
    )

    facilities = models.TextField(
        blank=True,
        help_text="Describe the academy's facilities and training environment.",
    )

    mission = models.TextField(blank=True)

    vision = models.TextField(blank=True)

    philosophy = models.TextField(blank=True)

    featured_image = models.ImageField(
        upload_to="academy/",
        blank=True,
        null=True,
    )

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Academy Profile"
        verbose_name_plural = "Academy Profile"

    def __str__(self):
        return self.heading

    def save(self, *args, **kwargs):
        if not self.pk and AcademyProfile.objects.exists():
            raise ValueError(
                "Only one AcademyProfile record is allowed."
            )

        return super().save(*args, **kwargs)


class AgeGroup(models.Model):
    name = models.CharField(
        max_length=50,
        unique=True,
        help_text="Example: U7, U9, U11, U13",
    )

    min_age = models.PositiveSmallIntegerField()
    max_age = models.PositiveSmallIntegerField()

    description = models.TextField(blank=True)

    display_order = models.PositiveIntegerField(default=0)

    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["display_order", "min_age"]
        verbose_name = "Age Group"
        verbose_name_plural = "Age Groups"

    def __str__(self):
        return self.name

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.max_age < self.min_age:
            raise ValidationError(
                "Maximum age cannot be lower than minimum age."
            )


class Programme(models.Model):
    name = models.CharField(max_length=150)

    age_group = models.ForeignKey(
        AgeGroup,
        on_delete=models.PROTECT,
        related_name="programmes",
        blank=True,
        null=True,
        help_text="Leave empty for programmes open to all age groups.",
    )

    short_description = models.CharField(max_length=300)

    fee_amount = models.DecimalField(
    max_digits=10,
    decimal_places=2,
    null=True,
    blank=True,
    help_text="Leave blank if the programme fee is not yet set.",
    )

    fee_currency = models.CharField(
        max_length=3,
        default="KES",
        help_text="Three-letter currency code, e.g. KES, USD, GBP.",
    )

    training_schedule = models.TextField(
        blank=True,
        help_text="Training days, times and session arrangements.",
    )

    description = models.TextField(blank=True)


    objectives = models.TextField(
        blank=True,
        help_text="What players should achieve through this programme.",
    )

    skills_developed = models.TextField(
        blank=True,
        help_text="Football and personal skills developed.",
    )

    training_approach = models.TextField(
        blank=True,
        help_text="Explain how training sessions are conducted.",
    )

    eligibility = models.TextField(
        blank=True,
        help_text="Age, experience or other entry requirements.",
    )

    
    image = models.ImageField(
        upload_to="programmes/",
        blank=True,
        null=True,
    )

    is_featured = models.BooleanField(default=False)

    is_active = models.BooleanField(default=True)

    display_order = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order", "name"]
        verbose_name = "Programme"
        verbose_name_plural = "Programmes"

    def __str__(self):
        if self.age_group:
            return f"{self.name} ({self.age_group.name})"

        return self.name

class Season(models.Model):
    name = models.CharField(
        max_length=100,
        unique=True,
        help_text="Example: 2026 Season or 2026/2027 Season",
    )

    start_date = models.DateField()
    end_date = models.DateField()

    is_current = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-start_date"]
        verbose_name = "Season"
        verbose_name_plural = "Seasons"

    def __str__(self):
        return self.name

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.end_date < self.start_date:
            raise ValidationError(
                "Season end date cannot be before its start date."
            )


class Team(models.Model):
    name = models.CharField(
        max_length=100,
        help_text="Example: U11 Lions or U13 Blue",
    )

    age_group = models.ForeignKey(
        AgeGroup,
        on_delete=models.PROTECT,
        related_name="teams",
    )

    season = models.ForeignKey(
        Season,
        on_delete=models.PROTECT,
        related_name="teams",
    )

    description = models.TextField(blank=True)

    logo = models.ImageField(
        upload_to="teams/logos/",
        blank=True,
        null=True,
    )

    cover_image = models.ImageField(
        upload_to="teams/covers/",
        blank=True,
        null=True,
    )

    is_active = models.BooleanField(default=True)

    display_order = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order", "age_group__min_age", "name"]
        verbose_name = "Team"
        verbose_name_plural = "Teams"

        constraints = [
            models.UniqueConstraint(
                fields=["name", "age_group", "season"],
                name="unique_team_per_age_group_season",
            ),
        ]

    def __str__(self):
        return f"{self.name} - {self.season.name}"
