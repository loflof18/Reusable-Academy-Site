
from django.contrib import admin

from .models import (
    AcademyEvent,GalleryAlbum,GalleryPhoto,
    EventRegistration,Match,
    NewsArticle,NewsCategory,
    ContactEnquiry,
    PartnerSponsor
)


@admin.register(NewsCategory)
class NewsCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_active")
    list_editable = ("is_active",)
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


@admin.register(NewsArticle)
class NewsArticleAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "category",
        "status",
        "published_at",
        "author",
    )
    list_filter = ("status", "category", "published_at")
    search_fields = ("title", "excerpt", "content")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "published_at"

    fieldsets = (
        ("Article", {
            "fields": (
                "title",
                "slug",
                "category",
                "excerpt",
                "content",
                "featured_image",
            )
        }),
        ("Publication", {
            "fields": (
                "status",
                "published_at",
                "author",
            )
        }),
        ("SEO", {
            "fields": (
                "seo_title",
                "meta_description",
            )
        }),
        ("System information", {
            "fields": ("created_at", "updated_at")
        }),
    )


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = (
        "team",
        "opponent",
        "match_date",
        "venue_type",
        "status",
        "goals_for",
        "goals_against",
    )
    list_filter = ("status", "venue_type", "team__season")
    search_fields = ("team__name", "opponent", "competition", "venue")
    date_hierarchy = "match_date"
    autocomplete_fields = ("team",)


@admin.register(AcademyEvent)
class AcademyEventAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "event_type",
        "start_date",
        "status",
        "capacity",
    )
    list_filter = ("event_type", "status", "start_date")
    search_fields = ("title", "venue", "description")
    prepopulated_fields = {"slug": ("title",)}
    date_hierarchy = "start_date"


@admin.register(EventRegistration)
class EventRegistrationAdmin(admin.ModelAdmin):
    list_display = (
        "event",
        "player",
        "status",
        "registered_at",
    )
    list_filter = ("status", "event")
    search_fields = (
        "event__title",
        "player__first_name",
        "player__last_name",
    )
    readonly_fields = ("registered_at", "updated_at")
@admin.register(ContactEnquiry)
class ContactEnquiryAdmin(admin.ModelAdmin):

    list_display = (
        "full_name",
        "email",
        "subject",
        "status",
        "created_at",
    )

    list_filter = (
        "status",
        "created_at",
    )

    search_fields = (
        "full_name",
        "email",
        "subject",
        "message",
    )

    list_editable = ("status",)

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = ("-created_at",)

class GalleryPhotoInline(admin.TabularInline):
    model = GalleryPhoto
    extra = 1


@admin.register(GalleryAlbum)
class GalleryAlbumAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "is_published",
        "display_order",
        "created_at",
    )

    list_filter = ("is_published",)
    search_fields = ("title", "description")
    prepopulated_fields = {"slug": ("title",)}
    list_editable = ("is_published", "display_order")

    inlines = [GalleryPhotoInline]

@admin.register(PartnerSponsor)
class PartnerSponsorAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "category",
        "is_active",
        "display_order",
    )
    list_filter = ("category", "is_active")
    search_fields = ("name", "description")
    list_editable = ("is_active", "display_order")
    readonly_fields = ("created_at", "updated_at")
