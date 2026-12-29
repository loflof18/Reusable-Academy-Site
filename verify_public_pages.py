from django.test import Client
from django.urls import reverse
from apps.core.models import Programme

client = Client()

pages = [
    ("Home", reverse("core:home")),
    ("About", reverse("core:about")),
    ("Programmes", reverse("core:programmes")),
    ("Teams", reverse("core:teams")),
    ("Coaching Staff", reverse("core:coaching_staff")),
]

for programme in Programme.objects.filter(is_active=True):
    pages.append((
        f"Programme: {programme.name}",
        reverse("core:programme_detail", args=[programme.pk])
    ))

for name, url in pages:
    response = client.get(url)
    print(f"{name}: HTTP {response.status_code} - {url}")
