
from django.shortcuts import get_object_or_404, render

from apps.coaches.models import CoachTeamAssignment
from apps.players.models import PlayerRegistration, TeamAssignment

from .decorators import coach_required


@coach_required
def dashboard(request):
    coach = request.user.coach_profile

    assignments = (
        CoachTeamAssignment.objects
        .filter(
            coach=coach,
            is_active=True,
            team__is_active=True,
        )
        .select_related(
            "team",
            "team__age_group",
            "team__season",
        )
    )

    context = {
        "coach": coach,
        "assignments": assignments,
        "total_teams": assignments.count(),
    }

    return render(
        request,
        "coach_portal/dashboard.html",
        context,
    )


@coach_required
def my_teams(request):
    coach = request.user.coach_profile

    assignments = (
        CoachTeamAssignment.objects
        .filter(
            coach=coach,
            is_active=True,
            team__is_active=True,
        )
        .select_related(
            "team",
            "team__age_group",
            "team__season",
        )
    )

    return render(
        request,
        "coach_portal/my_teams.html",
        {"assignments": assignments},
    )


@coach_required
def team_detail(request, team_id):
    coach = request.user.coach_profile

    # Confirm that this coach has an active assignment to this team.
    coach_assignment = get_object_or_404(
        CoachTeamAssignment.objects.select_related(
            "team",
            "team__age_group",
            "team__season",
        ),
        coach=coach,
        team_id=team_id,
        is_active=True,
        team__is_active=True,
    )

    team = coach_assignment.team

    # Retrieve the approved players currently assigned to this team.
    players = (
        TeamAssignment.objects
        .filter(
            team=team,
            is_active=True,
            registration__status=PlayerRegistration.Status.APPROVED,
            registration__season=team.season,
            registration__player__is_active=True,
        )
        .select_related(
            "registration__player",
            "registration__age_group",
            "registration__season",
        )
        .order_by(
            "registration__player__first_name",
            "registration__player__last_name",
        )
    )

    context = {
        "team": team,
        "coach_assignment": coach_assignment,
        "players": players,
        "total_players": players.count(),
    }

    return render(
        request,
        "coach_portal/team_detail.html",
        context,
    )
