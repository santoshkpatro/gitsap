from gitsap.views.repository.base import RepositoryPageView


class RepositoryMonitoringView(RepositoryPageView):
    """URL: /<owner>/<slug>/monitoring/  (placeholder page)"""

    template_name = "repository/monitoring/index.html"
    active_nav = "monitoring"
