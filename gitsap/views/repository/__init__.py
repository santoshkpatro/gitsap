"""Repository views: one module per sidebar section."""

from gitsap.views.repository.source import (
    RepositoryArchiveView,
    RepositoryBlobView,
    RepositorySourceView,
    RepositoryTreeView,
)
from gitsap.views.repository.issues import RepositoryIssuesView
from gitsap.views.repository.compare import RepositoryCompareView
from gitsap.views.repository.pulls import RepositoryPullsView
from gitsap.views.repository.commits import RepositoryCommitsView
from gitsap.views.repository.pipelines import RepositoryPipelinesView
from gitsap.views.repository.environments import RepositoryEnvironmentsView
from gitsap.views.repository.artifacts import RepositoryArtifactsView
from gitsap.views.repository.security import RepositorySecurityView
from gitsap.views.repository.monitoring import RepositoryMonitoringView
from gitsap.views.repository.settings import RepositorySettingsView

__all__ = [
    "RepositoryArchiveView",
    "RepositoryBlobView",
    "RepositorySourceView",
    "RepositoryTreeView",
    "RepositoryIssuesView",
    "RepositoryCompareView",
    "RepositoryPullsView",
    "RepositoryCommitsView",
    "RepositoryPipelinesView",
    "RepositoryEnvironmentsView",
    "RepositoryArtifactsView",
    "RepositorySecurityView",
    "RepositoryMonitoringView",
    "RepositorySettingsView",
]
