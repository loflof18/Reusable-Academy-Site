from django.db.models import Q
from django.shortcuts import  get_object_or_404, render

from .models import TeamAssignment


def player_directory(request):
    search_query = request.GET.get("q", "").strip()

    assignments = TeamAssignment.objects.filter(
        is_active=True,
        registration__status="approved",
        registration__public_profile_consent=True,
        registration__season__is_current=True,
        registration__season__is_active=True,
        registration__player__is_active=True,
        team__is_active=True,
    ).select_related(
        "registration__player",
        "registration__age_group",
        "registration__season",
        "team",
    ).order_by(
        "registration__age_group__min_age",
        "registration__player__first_name",
        "registration__player__last_name",
    )

    if search_query:
        assignments = assignments.filter(
            Q(registration__player__first_name__icontains=search_query)
            | Q(team__name__icontains=search_query)
            | Q(registration__age_group__name__icontains=search_query)
        )

    context = {
        "assignments": assignments,
        "search_query": search_query,
    }

    return render(request, "public/players.html", context)
def player_detail(request, player_id):
    assignment = get_object_or_404(
        TeamAssignment.objects.select_related(
            "registration__player",
            "registration__age_group",
            "team",
        ),
        registration__player_id=player_id,
        registration__status="approved",
        registration__public_profile_consent=True,
        registration__season__is_current=True,
        registration__season__is_active=True,
        registration__player__is_active=True,
        team__is_active=True,
        is_active=True,
    )

    return render(
        request,
        "public/player_detail.html",
        {"assignment": assignment},
    )