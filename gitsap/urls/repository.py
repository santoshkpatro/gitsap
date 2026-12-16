from django.urls import path, re_path

from gitsap.views.repository.collaborators import RepositoryCollaboratorsView
from gitsap.views.repository.commits import RepositoryCommitsView
from gitsap.views.repository.compare import RepositoryCompareView
from gitsap.views.repository.environments import RepositoryEnvironmentsView
from gitsap.views.repository.issues import (
    RepositoryIssueAssigneesView,
    RepositoryIssueCommentView,
    RepositoryIssueDetailView,
    RepositoryIssueNewView,
    RepositoryIssuesView,
)
from gitsap.views.repository.monitoring import RepositoryMonitoringView
from gitsap.views.repository.pipelines import RepositoryPipelinesView
from gitsap.views.repository.pulls import RepositoryPullsView
from gitsap.views.repository.security import RepositorySecurityView
from gitsap.views.repository.settings import RepositorySettingsView
from gitsap.views.repository.source import (
    RepositoryArchiveView,
    RepositoryBlobView,
    RepositoryGitHttpView,
    RepositorySourceView,
    RepositoryTreeView,
)
from gitsap.views.repository.wiki import RepositoryWikiView

# Included under /<owner>/ (see gitsap/urls/__init__.py), so every route
# here starts with the repository's slug: /<owner>/<slug>/...
# fmt: off
urlpatterns = [
    re_path(r"^(?P<slug>[^/]+)\.git(?:/(?P<action>info/refs|git-upload-pack|git-receive-pack))?/?$", RepositoryGitHttpView.as_view(), name="repository-git-http-view"),
    path("<str:slug>/",                                 RepositorySourceView.as_view(), name="repository-source-view"),
    path("<str:slug>/tree/",                            RepositoryTreeView.as_view(), name="repository-tree-view"),
    path("<str:slug>/tree/<path:path>",                 RepositoryTreeView.as_view(), name="repository-tree-view"),
    path("<str:slug>/blob/<path:path>",                 RepositoryBlobView.as_view(), name="repository-blob-view"),
    path("<str:slug>/issues/",                          RepositoryIssuesView.as_view(), name="repository-issues-view"),
    path("<str:slug>/issues/new/",                      RepositoryIssueNewView.as_view(), name="repository-issue-new-view"),
    path("<str:slug>/issues/<int:number>/",             RepositoryIssueDetailView.as_view(), name="repository-issue-detail-view"),
    path("<str:slug>/issues/<int:number>/comments/",    RepositoryIssueCommentView.as_view(), name="repository-issue-comment-view"),
    path("<str:slug>/issues/<int:number>/assignees/",   RepositoryIssueAssigneesView.as_view(), name="repository-issue-assignees-view"),
    path("<str:slug>/compare/",                         RepositoryCompareView.as_view(), name="repository-compare-view"),
    path("<str:slug>/pulls/",                           RepositoryPullsView.as_view(), name="repository-pulls-view"),
    path("<str:slug>/commits/",                         RepositoryCommitsView.as_view(), name="repository-commits-view"),
    path("<str:slug>/wiki/",                            RepositoryWikiView.as_view(), name="repository-wiki-view"),
    path("<str:slug>/pipelines/",                       RepositoryPipelinesView.as_view(), name="repository-pipelines-view"),
    path("<str:slug>/environments/",                    RepositoryEnvironmentsView.as_view(), name="repository-environments-view"),
    path("<str:slug>/security/",                        RepositorySecurityView.as_view(), name="repository-security-view"),
    path("<str:slug>/monitoring/",                      RepositoryMonitoringView.as_view(), name="repository-monitoring-view"),
    path("<str:slug>/collaborators/",                   RepositoryCollaboratorsView.as_view(), name="repository-collaborators-view"),
    path("<str:slug>/settings/",                        RepositorySettingsView.as_view(), name="repository-settings-view"),
    re_path(r"^(?P<slug>[^/]+)/archive\.(?P<format>zip|tar\.gz)$", RepositoryArchiveView.as_view(), name="repository-archive-view"),
]
