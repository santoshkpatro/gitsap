from gitsap.views.repository.base import RepositoryPageView


class RepositoryArtifactsView(RepositoryPageView):
    """URL: /<owner>/<slug>/artifacts/  (placeholder page)"""

    template_name = "repository/artifacts/index.html"
    active_nav = "artifacts"
