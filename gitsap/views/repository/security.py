from gitsap.views.repository.base import RepositoryPageView


class RepositorySecurityView(RepositoryPageView):
    """URL: /<owner>/<slug>/security/  (placeholder page)"""

    template_name = "repository/security/index.html"
    active_nav = "security"
