from django import forms

from apps.players.models import GuardianRelationship
from .models import ContactEnquiry

class EventRegistrationForm(forms.Form):
    player = forms.ModelChoiceField(
        queryset=GuardianRelationship.objects.none(),
        label="Select child",
        empty_label="Choose a child",
    )

    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            "rows": 3,
            "placeholder": "Optional information about this registration",
        }),
    )

    def __init__(self, *args, guardian, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["player"].queryset = (
            GuardianRelationship.objects
            .filter(guardian=guardian)
            .select_related("player")
            .order_by("player__first_name")
        )

        self.fields["player"].label_from_instance = (
            lambda relationship: str(relationship.player)
        )

class ContactEnquiryForm(forms.ModelForm):

    # Simple honeypot field for basic bot filtering.
    website = forms.CharField(
        required=False,
        widget=forms.HiddenInput(),
    )

    class Meta:
        model = ContactEnquiry
        fields = [
            "full_name",
            "email",
            "phone",
            "subject",
            "message",
        ]

        widgets = {
            "full_name": forms.TextInput(attrs={
                "placeholder": "Your full name",
            }),
            "email": forms.EmailInput(attrs={
                "placeholder": "Your email address",
            }),
            "phone": forms.TextInput(attrs={
                "placeholder": "Your phone number (optional)",
            }),
            "subject": forms.TextInput(attrs={
                "placeholder": "What is your enquiry about?",
            }),
            "message": forms.Textarea(attrs={
                "rows": 6,
                "placeholder": "Write your message here...",
            }),
        }

    def clean_website(self):
        website = self.cleaned_data.get("website")

        if website:
            raise forms.ValidationError(
                "Invalid submission."
            )

        return website