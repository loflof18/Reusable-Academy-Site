from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.db import transaction

from apps.coaches.models import CoachTeamAssignment
from apps.players.models import PlayerRegistration, TeamAssignment

from .decorators import coach_required
from .forms import TrainingSessionForm
from .models import TrainingAttendance, TrainingSession


def _get_coach_team(coach, team_id):
    assignment = get_object_or_404(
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
    return assignment


def _get_team_players(team):
    return (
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

    return render(request, "coach_portal/dashboard.html", context)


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
    coach_assignment = _get_coach_team(coach, team_id)
    team = coach_assignment.team

    players = _get_team_players(team)

    upcoming_sessions = (
        TrainingSession.objects
        .filter(
            team=team,
            status=TrainingSession.Status.SCHEDULED,
        )
        .order_by("session_date", "start_time")[:5]
    )

    context = {
        "team": team,
        "coach_assignment": coach_assignment,
        "players": players,
        "total_players": players.count(),
        "upcoming_sessions": upcoming_sessions,
    }

    return render(
        request,
        "coach_portal/team_detail.html",
        context,
    )


@coach_required
def player_detail(request, team_id, player_id):
    coach = request.user.coach_profile
    coach_assignment = _get_coach_team(coach, team_id)
    team = coach_assignment.team

    player_assignment = get_object_or_404(
        TeamAssignment.objects.select_related(
            "registration__player",
            "registration__age_group",
            "registration__season",
        ),
        team=team,
        registration__player_id=player_id,
        registration__status=PlayerRegistration.Status.APPROVED,
        registration__season=team.season,
        is_active=True,
        registration__player__is_active=True,
    )

    player = player_assignment.registration.player
    registration = player_assignment.registration

    guardians = (
        player.guardian_relationships
        .select_related("guardian", "guardian__user")
        .order_by("-is_primary")
    )

    context = {
        "team": team,
        "player": player,
        "registration": registration,
        "player_assignment": player_assignment,
        "guardians": guardians,
    }

    return render(
        request,
        "coach_portal/player_detail.html",
        context,
    )


@coach_required
def training_sessions(request, team_id):
    coach = request.user.coach_profile
    coach_assignment = _get_coach_team(coach, team_id)
    team = coach_assignment.team

    sessions = (
        TrainingSession.objects
        .filter(team=team)
        .select_related("coach__user")
        .order_by("-session_date", "-start_time")
    )

    return render(
        request,
        "coach_portal/training_sessions.html",
        {
            "team": team,
            "sessions": sessions,
        },
    )


@coach_required
def training_session_create(request, team_id):
    coach = request.user.coach_profile
    coach_assignment = _get_coach_team(coach, team_id)
    team = coach_assignment.team

    if request.method == "POST":
        form = TrainingSessionForm(request.POST)

        if form.is_valid():
            session = form.save(commit=False)
            session.team = team
            session.coach = coach
            session.save()

            messages.success(
                request,
                "Training session created successfully.",
            )

            return redirect(
                "coach_portal:training_session_detail",
                team_id=team.id,
                session_id=session.id,
            )
    else:
        form = TrainingSessionForm()

    return render(
        request,
        "coach_portal/training_session_form.html",
        {
            "form": form,
            "team": team,
            "page_title": "Schedule Training Session",
        },
    )


@coach_required
def training_session_detail(request, team_id, session_id):
    coach = request.user.coach_profile
    coach_assignment = _get_coach_team(coach, team_id)
    team = coach_assignment.team

    session = get_object_or_404(
        TrainingSession.objects.select_related("coach__user"),
        id=session_id,
        team=team,
    )

    return render(
        request,
        "coach_portal/training_session_detail.html",
        {
            "team": team,
            "session": session,
        },
    )


@coach_required
def training_session_update(request, team_id, session_id):
    coach = request.user.coach_profile
    coach_assignment = _get_coach_team(coach, team_id)
    team = coach_assignment.team

    session = get_object_or_404(
        TrainingSession,
        id=session_id,
        team=team,
    )

    if request.method == "POST":
        form = TrainingSessionForm(request.POST, instance=session)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Training session updated successfully.",
            )

            return redirect(
                "coach_portal:training_session_detail",
                team_id=team.id,
                session_id=session.id,
            )
    else:
        form = TrainingSessionForm(instance=session)

    return render(
        request,
        "coach_portal/training_session_form.html",
        {
            "form": form,
            "team": team,
            "session": session,
            "page_title": "Update Training Session",
        },
    )


@coach_required
def training_attendance(request, team_id, session_id):
    coach = request.user.coach_profile
    coach_assignment = _get_coach_team(coach, team_id)
    team = coach_assignment.team

    session = get_object_or_404(
        TrainingSession,
        id=session_id,
        team=team,
    )

    if session.status == TrainingSession.Status.CANCELLED:
        messages.error(
            request,
            "Attendance cannot be recorded for a cancelled session.",
        )
        return redirect(
            "coach_portal:training_session_detail",
            team_id=team.id,
            session_id=session.id,
        )

    assignments = list(_get_team_players(team))

    existing_records = {
        record.team_assignment_id: record
        for record in TrainingAttendance.objects.filter(
            session=session,
            team_assignment__in=assignments,
        )
    }

    if request.method == "POST":
        valid_statuses = {
            value for value, label in TrainingAttendance.Status.choices
        }

        attendance_data = []

        for assignment in assignments:
            assignment_id = assignment.id
            status = request.POST.get(
                f"status_{assignment_id}",
                "",
            )
            notes = request.POST.get(
                f"notes_{assignment_id}",
                "",
            ).strip()

            if status not in valid_statuses:
                messages.error(
                    request,
                    "Invalid attendance status submitted. "
                    "Please review the form and try again.",
                )
                return redirect(
                    "coach_portal:training_attendance",
                    team_id=team.id,
                    session_id=session.id,
                )

            attendance_data.append(
                (assignment, status, notes)
            )

        with transaction.atomic():
            for assignment, status, notes in attendance_data:
                TrainingAttendance.objects.update_or_create(
                    session=session,
                    team_assignment=assignment,
                    defaults={
                        "status": status,
                        "notes": notes,
                        "recorded_by": request.user,
                    },
                )

        messages.success(
            request,
            "Training attendance saved successfully.",
        )

        return redirect(
            "coach_portal:training_attendance",
            team_id=team.id,
            session_id=session.id,
        )

    roster = [
        {
            "assignment": assignment,
            "attendance": existing_records.get(assignment.id),
        }
        for assignment in assignments
    ]

    recorded_count = len(existing_records)

    return render(
        request,
        "coach_portal/training_attendance.html",
        {
            "team": team,
            "session": session,
            "roster": roster,
            "recorded_count": recorded_count,
            "total_players": len(roster),
            "attendance_choices": TrainingAttendance.Status.choices,
        },
    )
