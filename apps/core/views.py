from time import timezone

from django.shortcuts import render, get_object_or_404
from apps.core.context_processors import site_settings
from apps.players.models import TeamAssignment
from apps.coaches.models import CoachProfile
from apps.public_content.models import AcademyEvent
from .models import (
    AcademyStatistic,
    AcademyProfile,Programme,
    Team,Season,
    SiteSettings,
)


def home(request):
    from apps.public_content.models import AcademyEvent, Match, NewsArticle,PartnerSponsor
    from django.utils import timezone
    statistics = AcademyStatistic.objects.filter(is_active=True)
    profile = AcademyProfile.objects.first()
    featured_programmes = Programme.objects.filter(is_featured=True, is_active=True)
    site_settings = SiteSettings.objects.first()

    context = {
        "statistics": statistics,
        "profile": profile,
        "featured_programmes": featured_programmes,

        "latest_news": (
            NewsArticle.objects.filter(status="published")
            .order_by("-published_at")[:3]
            if site_settings and site_settings.enable_news else []
        ),

        "upcoming_matches": (
            Match.objects.filter(
                match_date__date__gte=timezone.localdate(),
            )
            .exclude(status="cancelled")
            .select_related("team")
            .order_by("match_date")[:3]
        ),

        "upcoming_events": (
            AcademyEvent.objects.filter(
                status="published",
                start_date__gte=timezone.now(),
            )
            .order_by("start_date")[:3]
            if site_settings and site_settings.enable_events else []
        ),

        "partners_sponsors":
             PartnerSponsor.objects.filter(
                is_active=True
        ).order_by("display_order", "name"),
    }

    return render(request, "public/home.html", context)

def about(request):
    profile = AcademyProfile.objects.first()

    context = {
        "profile": profile,
    }

    return render(request, "public/about.html", context)

def programmes(request):
    programme_list = Programme.objects.filter(
        is_active=True
    ).select_related("age_group")

    return render(
        request,
        "public/programmes.html",
        {"programmes": programme_list},
    )
def programme_detail(request, pk):
    programme = get_object_or_404(
        Programme.objects.select_related("age_group"),
        pk=pk,
        is_active=True,
    )

    return render(
        request,
        "public/programme_detail.html",
        {"programme": programme},
    )

def teams(request):
    current_season = Season.objects.filter(
        is_current=True,
        is_active=True
    ).first()

    teams = Team.objects.filter(
        is_active=True,
        season__is_active=True
    ).select_related(
        "age_group",
        "season"
    ).order_by(
        "display_order",
        "age_group__min_age",
        "name"
    )

    if current_season:
        teams = teams.filter(season=current_season)

    context = {
        "teams": teams,
        "current_season": current_season,
    }

    return render(request, "public/teams.html", context)


def team_detail(request, pk):
    team = get_object_or_404(
        Team.objects.select_related(
            "age_group",
            "season",
        ),
        pk=pk,
        is_active=True,
        season__is_active=True,
    )

    players = TeamAssignment.objects.filter(
        team=team,
        is_active=True,
        registration__status="approved",
        registration__public_profile_consent=True,
        registration__season=team.season,
        registration__player__is_active=True,
    ).select_related(
        "registration__player",
        "registration__age_group",
    ).order_by(
        "registration__player__first_name",
        "registration__player__last_name",
    )

    context = {
        "team": team,
        "players": players,
    }

    return render(
        request,
        "public/team_detail.html",
        context,
    )
def coaching_staff(request):
    coaches = CoachProfile.objects.filter(
        is_active=True,
        user__is_active=True,
    ).select_related(
        "user",
    ).order_by(
        "user__first_name",
        "user__last_name",
    )

    return render(
        request,
        "public/coaching_staff.html",
        {"coaches": coaches},
    )