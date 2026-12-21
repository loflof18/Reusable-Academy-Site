
import csv
from datetime import date

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import render
from django.utils.dateparse import parse_date

from apps.coaches.models import CoachTeamAssignment
from apps.coach_portal.models import TrainingAttendance
from apps.core.models import Team


def _report_access(request):
    """Return the teams this user is permitted to report on."""
    user = request.user

    if user.is_superuser or user.is_staff or user.role == "academy_admin":
        return Team.objects.filter(is_active=True).select_related(
            "age_group", "season"
        ), True

    if user.role == "coach":
        try:
            coach = user.coach_profile
        except Exception:
            raise PermissionDenied("Coach profile not found.")

        if not coach.is_active:
            raise PermissionDenied("Your coach account is inactive.")

        team_ids = CoachTeamAssignment.objects.filter(
            coach=coach,
            is_active=True,
            team__is_active=True,
        ).values_list("team_id", flat=True)

        return Team.objects.filter(
            id__in=team_ids
        ).select_related("age_group", "season"), False

    raise PermissionDenied("You cannot access attendance reports.")


def _date_filters(request):
    start_date = parse_date(request.GET.get("start_date", ""))
    end_date = parse_date(request.GET.get("end_date", ""))

    if request.GET.get("start_date") and not start_date:
        raise ValueError("Invalid start date.")

    if request.GET.get("end_date") and not end_date:
        raise ValueError("Invalid end date.")

    if start_date and end_date and start_date > end_date:
        raise ValueError("Start date cannot be after end date.")

    return start_date, end_date


def _attendance_queryset(teams, start_date, end_date):
    records = TrainingAttendance.objects.filter(
        session__team__in=teams,
        session__status="completed",
    ).select_related(
        "session",
        "session__team",
        "team_assignment__registration__player",
        "team_assignment__registration",
    )

    if start_date:
        records = records.filter(session__session_date__gte=start_date)

    if end_date:
        records = records.filter(session__session_date__lte=end_date)

    return records


def _percentage(present, late, absent):
    denominator = present + late + absent

    if not denominator:
        return 0

    return round(((present + late) / denominator) * 100, 1)


@login_required
def attendance_dashboard(request):
    teams, is_admin = _report_access(request)

    try:
        start_date, end_date = _date_filters(request)
    except ValueError as error:
        start_date = end_date = None
        date_error = str(error)
    else:
        date_error = ""

    selected_team_id = request.GET.get("team", "")

    if selected_team_id:
        try:
            selected_team_id = int(selected_team_id)
        except (TypeError, ValueError):
            raise PermissionDenied("Invalid team selection.")

        if not teams.filter(id=selected_team_id).exists():
            raise PermissionDenied("You cannot report on this team.")

    records = _attendance_queryset(teams, start_date, end_date)

    team_rows = []

    for team in teams:
        team_records = records.filter(session__team=team)

        totals = team_records.aggregate(
            present=Count("id", filter=Q(status="present")),
            late=Count("id", filter=Q(status="late")),
            absent=Count("id", filter=Q(status="absent")),
            excused=Count("id", filter=Q(status="excused")),
            sessions=Count("session_id", distinct=True),
            players=Count("team_assignment_id", distinct=True),
        )

        totals["attendance_rate"] = _percentage(
            totals["present"],
            totals["late"],
            totals["absent"],
        )

        team_rows.append({
            "team": team,
            **totals,
        })

    player_rows = []

    if selected_team_id:
        selected_team = teams.get(id=selected_team_id)

        player_records = records.filter(
            session__team_id=selected_team_id
        )

        assignments = (
            player_records.values(
                "team_assignment_id",
                "team_assignment__registration__player__first_name",
                "team_assignment__registration__player__last_name",
            )
            .annotate(
                present=Count("id", filter=Q(status="present")),
                late=Count("id", filter=Q(status="late")),
                absent=Count("id", filter=Q(status="absent")),
                excused=Count("id", filter=Q(status="excused")),
                sessions=Count("session_id", distinct=True),
            )
            .order_by(
                "team_assignment__registration__player__first_name",
                "team_assignment__registration__player__last_name",
            )
        )

        for player in assignments:
            player["attendance_rate"] = _percentage(
                player["present"],
                player["late"],
                player["absent"],
            )
            player_rows.append(player)
    else:
        selected_team = None

    overall = records.aggregate(
        present=Count("id", filter=Q(status="present")),
        late=Count("id", filter=Q(status="late")),
        absent=Count("id", filter=Q(status="absent")),
        excused=Count("id", filter=Q(status="excused")),
        sessions=Count("session_id", distinct=True),
    )

    overall["attendance_rate"] = _percentage(
        overall["present"],
        overall["late"],
        overall["absent"],
    )

    context = {
        "team_rows": team_rows,
        "player_rows": player_rows,
        "teams": teams,
        "selected_team": selected_team,
        "selected_team_id": str(selected_team_id) if selected_team_id else "",
        "start_date": start_date,
        "end_date": end_date,
        "date_error": date_error,
        "overall": overall,
        "is_admin": is_admin,
    }

    return render(request, "reports/attendance_dashboard.html", context)


@login_required
def attendance_csv(request):
    teams, is_admin = _report_access(request)

    try:
        start_date, end_date = _date_filters(request)
    except ValueError as error:
        return HttpResponse(str(error), status=400)

    records = _attendance_queryset(teams, start_date, end_date)

    team_id = request.GET.get("team", "")

    if team_id:
        try:
            team_id = int(team_id)
        except ValueError:
            return HttpResponse("Invalid team selection.", status=400)

        if not teams.filter(id=team_id).exists():
            raise PermissionDenied("You cannot export this team.")

        records = records.filter(session__team_id=team_id)

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = (
        'attachment; filename="attendance_report.csv"'
    )

    writer = csv.writer(response)

    writer.writerow([
        "Session",
        "Date",
        "Team",
        "Player",
        "Attendance Status",
    ])

    for record in records.order_by(
        "session__session_date",
        "session__team__name",
        "team_assignment__registration__player__first_name",
    ):
        player = record.team_assignment.registration.player

        writer.writerow([
            record.session.title,
            record.session.session_date,
            record.session.team.name,
            str(player),
            record.get_status_display(),
        ])

    return response
