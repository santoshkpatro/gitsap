from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, re_path

from gitsap.views.accounts import AvatarView, LoginView, LogoutView
from gitsap.views.collaborators import CollaboratorsView
from gitsap.views.commits import CommitsView
from gitsap.views.compare import CompareView
from gitsap.views.config import ConfigView
from gitsap.views.environments import EnvironmentsView
from gitsap.views.home import DashboardView, HomeView
from gitsap.views.issues import (
    IssueAssigneesView,
    IssueCommentView,
    IssueDetailView,
    IssueNewView,
    IssuesView,
)
from gitsap.views.monitoring import MonitoringView
from gitsap.views.pipelines import PipelinesView
from gitsap.views.pulls import PullsView
from gitsap.views.security import SecurityView
from gitsap.views.settings import SettingsView
from gitsap.views.source import (
    ArchiveView,
    BlobView,
    GitHttpView,
    SourceView,
    TreeView,
)
from gitsap.views.wiki import WikiView

# fmt: off
# A repository's pages, included under /<owner>/: /<owner>/<slug>/...
repo_urlpatterns = [
    re_path(r"^(?P<slug>[^/]+)\.git(?:/(?P<action>info/refs|git-upload-pack|git-receive-pack))?/?$", GitHttpView.as_view(), name="git-http-view"),
    path("<str:slug>/",                                 SourceView.as_view(), name="source-view"),
    path("<str:slug>/tree/",                            TreeView.as_view(), name="tree-view"),
    path("<str:slug>/tree/<path:path>",                 TreeView.as_view(), name="tree-view"),
    path("<str:slug>/blob/<path:path>",                 BlobView.as_view(), name="blob-view"),
    path("<str:slug>/issues/",                          IssuesView.as_view(), name="issues-view"),
    path("<str:slug>/issues/new/",                      IssueNewView.as_view(), name="issue-new-view"),
    path("<str:slug>/issues/<int:number>/",             IssueDetailView.as_view(), name="issue-detail-view"),
    path("<str:slug>/issues/<int:number>/comments/",    IssueCommentView.as_view(), name="issue-comment-view"),
    path("<str:slug>/issues/<int:number>/assignees/",   IssueAssigneesView.as_view(), name="issue-assignees-view"),
    path("<str:slug>/compare/",                         CompareView.as_view(), name="compare-view"),
    path("<str:slug>/pulls/",                           PullsView.as_view(), name="pulls-view"),
    path("<str:slug>/commits/",                         CommitsView.as_view(), name="commits-view"),
    path("<str:slug>/wiki/",                            WikiView.as_view(), name="wiki-view"),
    path("<str:slug>/pipelines/",                       PipelinesView.as_view(), name="pipelines-view"),
    path("<str:slug>/environments/",                    EnvironmentsView.as_view(), name="environments-view"),
    path("<str:slug>/security/",                        SecurityView.as_view(), name="security-view"),
    path("<str:slug>/monitoring/",                      MonitoringView.as_view(), name="monitoring-view"),
    path("<str:slug>/collaborators/",                   CollaboratorsView.as_view(), name="collaborators-view"),
    path("<str:slug>/settings/",                        SettingsView.as_view(), name="settings-view"),
    re_path(r"^(?P<slug>[^/]+)/archive\.(?P<format>zip|tar\.gz)$", ArchiveView.as_view(), name="archive-view"),
]

# System pages live under /-/ ("-" can never be a username), so they can't
# clash with /<owner>/. Only /login/ sits at the top level.
system_urlpatterns = [
    path("accounts/login/", LoginView.as_view(), name="login-view"),
    path("accounts/logout/", LogoutView.as_view(), name="logout-view"),
    path("accounts/avatars/<str:username>.svg", AvatarView.as_view(), name="avatar-view"),
    path("config/", ConfigView.as_view(), name="config-view"),
    path("config/<slug:tab>/", ConfigView.as_view(), name="config-view"),
    path("admin/", admin.site.urls),
]

urlpatterns = [
    path("", HomeView.as_view(), name="home-view"),
    path("-/", include(system_urlpatterns)),
    # Everything below is /<owner>/...: keep these last, they match any name.
    path("<str:owner>/", DashboardView.as_view(), name="dashboard-view"),
    path("<str:owner>/", include(repo_urlpatterns)),
]

# Serve filesystem media in development. (static() does nothing when
# DEBUG is False; S3 media is served by signed URLs, not by Django.)
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
