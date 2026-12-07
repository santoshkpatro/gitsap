from django.conf import settings


def gitsap(request):
    """Values available in every template."""
    return {
        "GITSAP_VERSION": settings.GITSAP_VERSION,
    }
