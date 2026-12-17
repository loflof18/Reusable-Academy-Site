from django import forms
from datetime import date
from apps.core.models import AgeGroup, Season

from .models import (
    GuardianRelationship,
    PlayerRegistration,
    TeamAssignment,
    Player
)


class GuardianRelationshipForm(forms.ModelForm):

    class Meta:
        model = GuardianRelationship
        fields = "__all__"

    def clean(self):
        cleaned_data = super().clean()

        player = cleaned_data.get("player")
        is_primary = cleaned_data.get("is_primary")

        if player and is_primary:
            existing = GuardianRelationship.objects.filter(
                player=player,
                is_primary=True,
            )

            if self.instance.pk:
                existing = existing.exclude(pk=self.instance.pk)

            if existing.exists():
                raise forms.ValidationError(
                    "This player already has a primary guardian."
                )

        return cleaned_data



class PlayerRegistrationForm(forms.ModelForm):

    class Meta:
        model = PlayerRegistration
        fields = (
            "player",
            "season",
            "age_group",
            "status",
            "registration_method",
            "registered_by",
            "reviewed_by",
            "reviewed_at",
            "guardian_consent",
            "photo_consent",
            "public_profile_consent",
            "notes",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["status"].disabled = True



class TeamAssignmentForm(forms.ModelForm):

    class Meta:
        model = TeamAssignment
        fields = "__all__"

    def clean(self):
        cleaned_data = super().clean()

        assignment = TeamAssignment(
            registration=cleaned_data.get("registration"),
            team=cleaned_data.get("team"),
            is_active=cleaned_data.get("is_active"),
            end_date=cleaned_data.get("end_date"),
        )

        if self.instance.pk:
            assignment.pk = self.instance.pk
            assignment.assigned_date = self.instance.assigned_date

        assignment.full_clean()

        return cleaned_data


class GuardianChildRegistrationForm(forms.Form):

    first_name = forms.CharField(max_length=100)
    middle_name = forms.CharField(max_length=100, required=False)
    last_name = forms.CharField(max_length=100)

    date_of_birth = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date"})
    )

    gender = forms.ChoiceField(
        choices=Player.GENDER_CHOICES
    )

    nationality = forms.CharField(
        max_length=100,
        initial="Kenyan"
    )

    photo = forms.ImageField(required=False)

    age_group = forms.ModelChoiceField(
        queryset=AgeGroup.objects.none()
    )

    relationship = forms.ChoiceField(
        choices=GuardianRelationship.RELATIONSHIP_CHOICES
    )

    guardian_consent = forms.BooleanField(
        required=True,
        label="I confirm that I am the child's parent or legal guardian "
              "and consent to this registration."
    )

    photo_consent = forms.BooleanField(
        required=False,
        label="I consent to the academy using the child's photograph."
    )

    public_profile_consent = forms.BooleanField(
        required=False,
        label="I consent to the child's name, team and age group "
              "appearing on the public academy website."
    )

    medical_conditions = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 3})
    )

    allergies = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 3})
    )

    medications = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 3})
    )

    emergency_contact_name = forms.CharField(max_length=150)
    emergency_contact_phone = forms.CharField(max_length=20)

    emergency_contact_relationship = forms.CharField(
        max_length=50
    )

    def __init__(self, *args, season=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.season = season

        self.fields["age_group"].queryset = (
            AgeGroup.objects.filter(is_active=True)
        )

    def clean_date_of_birth(self):
        dob = self.cleaned_data["date_of_birth"]

        if dob >= date.today():
            raise forms.ValidationError(
                "The child's date of birth must be in the past."
            )

        return dob

    def clean(self):
        cleaned_data = super().clean()

        dob = cleaned_data.get("date_of_birth")
        age_group = cleaned_data.get("age_group")

        if dob and age_group and self.season:
            reference_date = self.season.start_date

            age = (
                reference_date.year
                - dob.year
                - (
                    (reference_date.month, reference_date.day)
                    < (dob.month, dob.day)
                )
            )

            if not age_group.min_age <= age <= age_group.max_age:
                self.add_error(
                    "age_group",
                    f"The child will be {age} years old at the start "
                    f"of the season and does not qualify for "
                    f"{age_group.name}."
                )

        return cleaned_data
