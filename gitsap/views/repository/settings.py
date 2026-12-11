from gitsap.views.repository.base import RepositoryPageView


class RepositorySettingsView(RepositoryPageView):
    """URL: /<owner>/<slug>/settings/  (placeholder page)"""

    template_name = "repository/settings/index.html"
    active_nav = "settings"
