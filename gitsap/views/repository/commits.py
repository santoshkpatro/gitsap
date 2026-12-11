from gitsap.views.repository.base import RepositoryPageView


class RepositoryCommitsView(RepositoryPageView):
    """URL: /<owner>/<slug>/commits/  (placeholder page)"""

    template_name = "repository/commits/index.html"
    active_nav = "commits"
