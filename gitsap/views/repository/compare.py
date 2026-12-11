from gitsap.views.repository.base import RepositoryPageView


class RepositoryCompareView(RepositoryPageView):
    """URL: /<owner>/<slug>/compare/  (placeholder page)"""

    template_name = "repository/compare/index.html"
    active_nav = "compare"
