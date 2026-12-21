from django.contrib import admin

from .models import ( 
    SiteSettings,
    AcademyStatistic,
    AcademyProfile,AgeGroup,Programme,
    Season,Team,
)

@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):

    list_display = (
        "academy_name",
        "contact_email",
        "contact_phone",
        "updated_at",
    )

    readonly_fields = ("updated_at",)

    fieldsets = (
        ("Academy Identity", {
            "fields": (
                "academy_name",
                "tagline",
                "logo",
                "favicon",
            ),
        }),
        ("Brand Colours", {
            "fields": (
                "primary_color",
                "secondary_color",
            ),
        }),
        ("Contact Information", {
            "fields": (
                "contact_email",
                "contact_phone",
                "physical_address",
                "website",
            ),
        }),
        ("Social Media", {
            "fields": (
                "facebook_url",
                "instagram_url",
                "youtube_url",
            ),
        }),
        ("Platform Features", {
            "fields": (
                "enable_news",
                "enable_gallery",
                "enable_events",
                "enable_player_portal",
            ),
        }),
        ("System Information", {
            "fields": ("updated_at",),
        }),
    )

@admin.register(AcademyStatistic)
class AcademyStatisticAdmin(admin.ModelAdmin):

    list_display = (
        "label",
        "value",
        "display_order",
        "is_active",
    )

    list_editable = (
        "value",
        "display_order",
        "is_active",
    )

    search_fields = ("label",)

    ordering = ("display_order",)


@admin.register(AcademyProfile)
class AcademyProfileAdmin(admin.ModelAdmin):

    list_display = (
        "heading",
        "updated_at",
    )

    readonly_fields = ("updated_at",)

    fieldsets = (
        ("Academy Introduction", {
            "fields": (
                "heading",
                "introduction",
                "featured_image",
            ),
        }),
        ("About the Academy", {
            "fields": (""
                "about_text",
                "history",
                "facilities",
                ),
        }),
        ("Academy Identity", {
            "fields": (
                "mission",
                "vision",
                "philosophy",
            ),
        }),
        ("System Information", {
            "fields": ("updated_at",),
        }),
    )


@admin.register(AgeGroup)
class AgeGroupAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "min_age",
        "max_age",
        "display_order",
        "is_active",
    )

    list_editable = (
        "display_order",
        "is_active",
    )

    search_fields = ("name",)

    ordering = ("display_order",)


@admin.register(Programme)
class ProgrammeAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "age_group",
        "is_featured",
        "is_active",
        "display_order",
    )

    list_filter = (
        "age_group",
        "is_featured",
        "is_active",
    )

    list_editable = (
        "is_featured",
        "is_active",
        "display_order",
    )

    search_fields = (
        "name",
        "short_description",
    )

    fieldsets = (
    ("Programme Information", {
        "fields": (
            "name",
            "age_group",
            "short_description",
            "description",
            "image",
        ),
    }),
    ("Fees and Schedule", {
        "fields": (
            "fee_amount",
            "fee_currency",
            "training_schedule",
        ),
    }),
    ("Development Details", {
        "fields": (
            "objectives",
            "skills_developed",
            "training_approach",
            "eligibility",
        ),
    }),
    ("Display Settings", {
        "fields": (
            "is_featured",
            "is_active",
            "display_order",
        ),
    }),
    )

    ordering = ("display_order", "name")


@admin.register(Season)
class SeasonAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "start_date",
        "end_date",
        "is_current",
        "is_active",
    )

    list_filter = ("is_current", "is_active")

    search_fields = ("name",)

    list_editable = ("is_current", "is_active")


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "age_group",
        "season",
        "is_active",
        "display_order",
    )

    list_filter = (
        "age_group",
        "season",
        "is_active",
    )

    list_editable = (
        "is_active",
        "display_order",
    )

    search_fields = ("name",)

    autocomplete_fields = ("age_group", "season")
