from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, re_path

from gitsap.views.accounts import AccountsLoginView
from gitsap.views.home import DashboardView
from gitsap.views.repository import (
    RepositoryArchiveView,
    RepositoryArtifactsView,
    RepositoryBlobView,
    RepositoryCommitsView,
    RepositoryCompareView,
    RepositoryEnvironmentsView,
    RepositoryIssuesView,
    RepositoryMonitoringView,
    RepositoryPipelinesView,
    RepositoryPullsView,
    RepositorySecurityView,
    RepositorySettingsView,
    RepositorySourceView,
    RepositoryTreeView,
)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/login/", AccountsLoginView.as_view(), name="accounts-login-view"),
    path("<str:owner>/", DashboardView.as_view(), name="home-dashboard-view"),
    path("<str:owner>/<str:slug>/", RepositorySourceView.as_view(), name="repository-source-view"),
    path("<str:owner>/<str:slug>/tree/<path:path>", RepositoryTreeView.as_view(), name="repository-tree-view"),
    path("<str:owner>/<str:slug>/blob/<path:path>", RepositoryBlobView.as_view(), name="repository-blob-view"),
    path("<str:owner>/<str:slug>/issues/", RepositoryIssuesView.as_view(), name="repository-issues-view"),
    path("<str:owner>/<str:slug>/compare/", RepositoryCompareView.as_view(), name="repository-compare-view"),
    path("<str:owner>/<str:slug>/pulls/", RepositoryPullsView.as_view(), name="repository-pulls-view"),
    path("<str:owner>/<str:slug>/commits/", RepositoryCommitsView.as_view(), name="repository-commits-view"),
    path("<str:owner>/<str:slug>/pipelines/", RepositoryPipelinesView.as_view(), name="repository-pipelines-view"),
    path("<str:owner>/<str:slug>/environments/", RepositoryEnvironmentsView.as_view(), name="repository-environments-view"),
    path("<str:owner>/<str:slug>/artifacts/", RepositoryArtifactsView.as_view(), name="repository-artifacts-view"),
    path("<str:owner>/<str:slug>/security/", RepositorySecurityView.as_view(), name="repository-security-view"),
    path("<str:owner>/<str:slug>/monitoring/", RepositoryMonitoringView.as_view(), name="repository-monitoring-view"),
    path("<str:owner>/<str:slug>/settings/", RepositorySettingsView.as_view(), name="repository-settings-view"),
    re_path(r"^(?P<owner>[^/]+)/(?P<slug>[^/]+)/archive\.(?P<format>zip|tar\.gz)$", RepositoryArchiveView.as_view(), name="repository-archive-view"),
]

# Serve filesystem media in development. (static() does nothing when
# DEBUG is False; S3 media is served by signed URLs, not by Django.)
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
