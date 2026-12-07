from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path

from gitsap.views.accounts import AccountsLoginView
from gitsap.views.repositories import RepositoryCodeView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/login/", AccountsLoginView.as_view(), name="accounts-login-view"),
    path("<str:owner>/<str:slug>/", RepositoryCodeView.as_view(), name="repository-code-view")
]

# Serve filesystem media in development. (static() does nothing when
# DEBUG is False; S3 media is served by signed URLs, not by Django.)
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
