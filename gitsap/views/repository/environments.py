from gitsap.views.repository.base import RepositoryPageView


class RepositoryEnvironmentsView(RepositoryPageView):
    """URL: /<owner>/<slug>/environments/  (placeholder page)"""

    template_name = "repository/environments/index.html"
    active_nav = "environments"
