from gitsap.views.repository.base import RepositoryPageView


class RepositoryPullsView(RepositoryPageView):
    """URL: /<owner>/<slug>/pulls/  (placeholder page)"""

    template_name = "repository/pulls/index.html"
    active_nav = "pulls"
