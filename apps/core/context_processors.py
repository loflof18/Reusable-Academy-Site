
from .models import SiteSettings


def site_settings(request):
    """
    Makes academy settings available to all Django templates.
    """

    settings = SiteSettings.objects.first()

    return {
        "site_settings": settings,
    }
