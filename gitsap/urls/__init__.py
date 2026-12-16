"""
The root URLconf (ROOT_URLCONF = "gitsap.urls"). Each area's routes live in
their own module next to this one, mirroring gitsap/views/:

    /login/              accounts login (top level)
    /-/accounts/...      gitsap/urls/accounts.py
    /-/admin/            Django admin
    /<owner>/            the owner's dashboard
    /<owner>/<slug>/...  gitsap/urls/repository.py
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from gitsap.views.accounts import AccountsLoginView
from gitsap.views.home import DashboardView

# System pages live under /-/ ("-" can never be a username), so they can't
# clash with /<owner>/. Only /login/ sits at the top level.
system_urlpatterns = [
    path("accounts/", include("gitsap.urls.accounts")),
    path("admin/", admin.site.urls),
]

# fmt: off
urlpatterns = [
    path("login/", AccountsLoginView.as_view(), name="accounts-login-view"),
    path("-/", include(system_urlpatterns)),
    # Everything below is /<owner>/...: keep these last, they match any name.
    path("<str:owner>/", DashboardView.as_view(), name="home-dashboard-view"),
    path("<str:owner>/", include("gitsap.urls.repository")),
]

# Serve filesystem media in development. (static() does nothing when
# DEBUG is False; S3 media is served by signed URLs, not by Django.)
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
