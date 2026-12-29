from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import redirect

from apps.core.models import SiteSettings
from apps.players.models import GuardianRelationship

from .models import AcademyEvent, Match, NewsArticle, EventRegistration, GalleryAlbum, GalleryPhoto
from .forms import EventRegistrationForm, ContactEnquiryForm
from .services import register_player_for_event

def _site_settings():
    return SiteSettings.objects.first()


def news_list(request):
    settings = _site_settings()

    if not settings or not settings.enable_news:
        raise Http404("News is not available.")

    articles = (
        NewsArticle.objects
        .filter(status="published")
        .select_related("category", "author")
        .order_by("-published_at", "-created_at")
    )

    return render(request, "public_content/news_list.html", {
        "articles": articles,
    })


def news_detail(request, slug):
    settings = _site_settings()

    if not settings or not settings.enable_news:
        raise Http404("News is not available.")

    article = get_object_or_404(
        NewsArticle.objects.select_related("category", "author"),
        slug=slug,
        status="published",
    )

    return render(request, "public_content/news_detail.html", {
        "article": article,
    })


def match_list(request):
    matches = (
        Match.objects
        .select_related("team", "team__age_group", "team__season")
        .exclude(status="cancelled")
        .order_by("match_date")
    )

    today = timezone.localdate()

    return render(request, "public_content/match_list.html", {
        "upcoming_matches": matches.filter(match_date__date__gte=today),
        "recent_results": matches.filter(
            status="completed",
            match_date__date__lt=today,
        ).order_by("-match_date")[:20],
    })


def match_detail(request, pk):
    match = get_object_or_404(
        Match.objects.select_related(
            "team", "team__age_group", "team__season"
        ),
        pk=pk,
    )

    return render(request, "public_content/match_detail.html", {
        "match": match,
    })


def event_list(request):
    settings = _site_settings()

    if not settings or not settings.enable_events:
        raise Http404("Events are not available.")

    events = (
        AcademyEvent.objects
        .filter(status="published")
        .order_by("start_date")
    )

    return render(request, "public_content/event_list.html", {
        "events": events,
    })


def event_detail(request, slug):
    settings = _site_settings()

    if not settings or not settings.enable_events:
        raise Http404("Events are not available.")

    event = get_object_or_404(
        AcademyEvent,
        slug=slug,
        status="published",
    )

    return render(request, "public_content/event_detail.html", {
        "event": event,
    })
@login_required
def event_register(request, slug):
    if request.user.role != "guardian":
        messages.error(
            request,
            "Only guardians can register children for events.",
        )
        return redirect("core:home")

    guardian = getattr(
        request.user,
        "guardian_profile",
        None,
    )

    if guardian is None:
        messages.error(
            request,
            "Your guardian profile could not be found.",
        )
        return redirect("accounts:dashboard")

    settings = _site_settings()

    if not settings or not settings.enable_events:
        raise Http404("Events are not available.")

    event = get_object_or_404(
        AcademyEvent,
        slug=slug,
        status=AcademyEvent.Status.PUBLISHED,
    )

    if request.method == "POST":
        form = EventRegistrationForm(
            request.POST,
            guardian=guardian,
        )

        if form.is_valid():
            try:
                registration = register_player_for_event(
                    event=event,
                    player=form.cleaned_data["player"].player,
                    guardian=guardian,
                    user=request.user,
                    notes=form.cleaned_data["notes"],
                )

                if registration.status == EventRegistration.Status.WAITLISTED:
                    messages.warning(
                        request,
                        "The event is full. Your child has been added to the waitlist.",
                    )
                else:
                    messages.success(
                        request,
                        "Your child's registration has been submitted and is pending confirmation.",
                    )

                return redirect("accounts:dashboard")

            except ValidationError as exc:
                form.add_error(None, exc.messages[0])

    else:
        form = EventRegistrationForm(guardian=guardian)

    return render(
        request,
        "public_content/event_register.html",
        {
            "event": event,
            "form": form,
        },
    )
def contact(request):

    site_settings = SiteSettings.objects.first()

    if request.method == "POST":
        form = ContactEnquiryForm(request.POST)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Thank you for contacting us. "
                "Your enquiry has been submitted successfully."
            )

            return redirect("public_content:contact")

    else:
        form = ContactEnquiryForm()

    return render(
        request,
        "public_content/contact.html",
        {
            "form": form,
            "site_settings": site_settings,
        },
    )
def gallery_list(request):
    settings = _site_settings()

    if not settings or not settings.enable_gallery:
        raise Http404("Gallery is not available.")

    albums = (
        GalleryAlbum.objects
        .filter(is_published=True)
        .prefetch_related("photos")
    )

    return render(
        request,
        "public_content/gallery_list.html",
        {"albums": albums},
    )


def gallery_detail(request, slug):
    settings = _site_settings()

    if not settings or not settings.enable_gallery:
        raise Http404("Gallery is not available.")

    album = get_object_or_404(
        GalleryAlbum.objects.prefetch_related("photos"),
        slug=slug,
        is_published=True,
    )

    photos = album.photos.filter(is_active=True)

    return render(
        request,
        "public_content/gallery_detail.html",
        {
            "album": album,
            "photos": photos,
        },
    )