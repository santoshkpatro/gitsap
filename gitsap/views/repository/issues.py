from gitsap.views.repository.base import RepositoryPageView


class RepositoryIssuesView(RepositoryPageView):
    """URL: /<owner>/<slug>/issues/  (placeholder page)"""

    template_name = "repository/issues/index.html"
    active_nav = "issues"
