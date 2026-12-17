
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from apps.coaches.models import CoachProfile


def coach_required(view_func):
    @login_required
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        if request.user.role != "coach":
            raise PermissionDenied(
                "You do not have permission to access the Coach Portal."
            )

        try:
            coach_profile = request.user.coach_profile
        except CoachProfile.DoesNotExist:
            raise PermissionDenied(
                "Your coach profile has not been configured."
            )

        if not coach_profile.is_active:
            raise PermissionDenied(
                "Your coach account is currently inactive."
            )

        return view_func(request, *args, **kwargs)

    return wrapper
