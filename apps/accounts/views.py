
from django.conf import settings
from django.contrib import messages
from django.core import signing
from django.core.mail import send_mail
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError

from apps.core.models import Season
from apps.players.models import (
    Guardian,GuardianRelationship,
    Player, PlayerRegistration
)
from apps.finance.models import Invoice, Payment, Payment, Receipt
from apps.players.forms import GuardianChildRegistrationForm
from .forms import GuardianSignupForm
from .models import User
from apps.public_content.models import EventRegistration


ACTIVATION_TOKEN_MAX_AGE = 60 * 60 * 24  # 24 hours


def guardian_signup(request):
    if request.user.is_authenticated:
        return redirect("core:home")

    if request.method == "POST":
        form = GuardianSignupForm(request.POST)

        if form.is_valid():
            with transaction.atomic():
                user = User.objects.create_user(
                    email=form.cleaned_data["email"],
                    password=form.cleaned_data["password1"],
                    first_name=form.cleaned_data["first_name"],
                    last_name=form.cleaned_data["last_name"],
                    phone_number=form.cleaned_data["phone_number"],
                    role=User.Role.GUARDIAN,
                    is_active=False,
                )

                Guardian.objects.create(
                    user=user,
                    first_name=user.first_name,
                    last_name=user.last_name,
                    phone_number=form.cleaned_data["phone_number"],
                    alternative_phone=form.cleaned_data["alternative_phone"],
                    email=user.email,
                    address=form.cleaned_data["address"],
                )

                token = signing.dumps(
                    {
                        "user_id": user.pk,
                        "email": user.email,
                    },
                    salt="accounts.guardian_activation",
                )

                activation_url = request.build_absolute_uri(
                    reverse(
                        "accounts:activate",
                        kwargs={"token": token},
                    )
                )
                if settings.DEBUG:
                    print("\n" + "=" * 70)
                    print("GUARDIAN ACTIVATION URL (development only):")
                    print(activation_url)
                    print("=" * 70 + "\n")

                message = (
                    f"Hello {user.first_name},\n\n"
                    "Thank you for creating an account with "
                    "Dej Football Academy.\n\n"
                    "Please verify your email address by opening "
                    "the link below:\n\n"
                    f"{activation_url}\n\n"
                    "This link expires in 24 hours.\n\n"
                    "If you did not create this account, "
                    "you can ignore this email."
                )

                send_mail(
                    subject="Verify your guardian account",
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email],
                    fail_silently=False,
                )

            return render(
                request,
                "accounts/verification_sent.html",
                {"email": user.email},
            )
    else:
        form = GuardianSignupForm()

    return render(
        request,
        "accounts/signup.html",
        {"form": form},
    )


def activate_guardian(request, token):
    try:
        data = signing.loads(
            token,
            salt="accounts.guardian_activation",
            max_age=ACTIVATION_TOKEN_MAX_AGE,
        )

        user = User.objects.get(
            pk=data["user_id"],
            email=data["email"],
            role=User.Role.GUARDIAN,
        )

    except (
        signing.BadSignature,
        signing.SignatureExpired,
        User.DoesNotExist,
        KeyError,
        TypeError,
    )as error:
        print("GUARDIAN ACTIVATION ERROR :",type(error).__name__, error)
        return render(
            request,
            "accounts/activation_invalid.html",
        )

    if user.is_active:
        messages.info(
            request,
            "Your account has already been activated. You can log in.",
        )
        return redirect("accounts:login")

    user.is_active = True
    user.save(update_fields=["is_active"])

    return render(
        request,
        "accounts/activation_success.html",
    )
@login_required
def guardian_dashboard(request):
    # Only guardians should access this dashboard.
    if request.user.role != User.Role.GUARDIAN:
        return redirect("core:home")

    # Get the guardian profile belonging to this account.
    guardian = getattr(request.user, "guardian_profile", None)

    if guardian is None:
        return redirect("core:home")

    # Retrieve only children linked to this guardian.
    relationships = guardian.player_relationships.select_related(
        "player"
    )

    # Retrieve registrations belonging to those children.
    registrations = PlayerRegistration.objects.filter(
        player__guardian_relationships__guardian=guardian
    ).select_related(
        "player",
        "season",
        "age_group",
    ).distinct()

    invoices = Invoice.objects.filter(
        registration__player__guardian_relationships__guardian=guardian
    ).select_related(
        "registration__player",
        "registration__season",
        "registration__age_group",
    ).distinct()

    receipts = Receipt.objects.filter(
        payment__invoice__registration__player__guardian_relationships__guardian=guardian,
        payment__status=Payment.Status.CONFIRMED,
    ).select_related(
        "payment__invoice__registration__player",
    ).distinct()

    event_registrations = (
    EventRegistration.objects
    .filter(
        player__guardian_relationships__guardian=guardian
    )
    .select_related("event", "player")
    .order_by("-registered_at")
    .distinct()
)

    context = {
        "guardian": guardian,
        "relationships": relationships,
        "registrations": registrations,
        "children_count": relationships.count(),
        "invoices": invoices,
        "receipts": receipts,
        "event_registrations": event_registrations,
    }

    return render(
        request,
        "accounts/guardian_dashboard.html",
        context,
    )

@login_required
def register_child(request):

    if request.user.role != User.Role.GUARDIAN:
        return redirect("core:home")

    guardian = getattr(request.user, "guardian_profile", None)

    if guardian is None:
        return redirect("core:home")

    season = Season.objects.filter(
        is_current=True,
        is_active=True,
    ).first()

    if season is None:
        messages.error(
            request,
            "Child registration is currently unavailable. "
            "There is no active current season."
        )
        return redirect("accounts:dashboard")

    if request.method == "POST":
        form = GuardianChildRegistrationForm(
            request.POST,
            request.FILES,
            season=season,
        )

        if form.is_valid():
            data = form.cleaned_data

            try:
                with transaction.atomic():

                    player = Player.objects.create(
                        first_name=data["first_name"],
                        middle_name=data["middle_name"],
                        last_name=data["last_name"],
                        date_of_birth=data["date_of_birth"],
                        gender=data["gender"],
                        nationality=data["nationality"],
                        photo=data.get("photo"),
                    )

                    GuardianRelationship.objects.create(
                        player=player,
                        guardian=guardian,
                        relationship=data["relationship"],
                        is_primary=True,
                        is_emergency_contact=True,
                        can_pick_up=True,
                        receives_notifications=True,
                    )

                    registration = PlayerRegistration(
                        player=player,
                        season=season,
                        age_group=data["age_group"],
                        registration_method=(
                            PlayerRegistration.RegistrationMethod.ONLINE
                        ),
                        registered_by=request.user,
                        status=PlayerRegistration.Status.PENDING,
                        guardian_consent=data["guardian_consent"],
                        photo_consent=data["photo_consent"],
                        public_profile_consent=(
                            data["public_profile_consent"]
                        ),
                        medical_conditions=data["medical_conditions"],
                        allergies=data["allergies"],
                        medications=data["medications"],
                        emergency_contact_name=(
                            data["emergency_contact_name"]
                        ),
                        emergency_contact_phone=(
                            data["emergency_contact_phone"]
                        ),
                        emergency_contact_relationship=(
                            data["emergency_contact_relationship"]
                        ),
                    )

                    registration.full_clean()
                    registration.save()

                messages.success(
                    request,
                    "Child registration submitted successfully."
                )

                return redirect("accounts:dashboard")

            except ValidationError as error:
                form.add_error(None, error)

    else:
        form = GuardianChildRegistrationForm(season=season)

    return render(
        request,
        "accounts/register_child.html",
        {
            "form": form,
            "season": season,
        },
    )
from django.contrib.auth.views import LoginView

class RoleBasedLoginView(LoginView):

    def get_success_url(self):
        user = self.request.user

        # Coaches go to the Coach Portal.
        if user.role == "coach":
            redirect_to = self.get_redirect_url()

            # Preserve a requested destination within the Coach Portal.
            if redirect_to and redirect_to.startswith("/coach/"):
                return redirect_to

            return reverse("coach_portal:dashboard")

        # Guardians go to their dashboard.
        if user.role == "guardian":
            return reverse("accounts:dashboard")

        # Academy administrators go to Django Admin.
        if user.role == "academy_admin":
            if user.is_staff or user.is_superuser:
                return reverse("admin:index")

        return reverse("core:home")