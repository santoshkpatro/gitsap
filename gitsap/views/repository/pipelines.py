from gitsap.views.repository.base import RepositoryPageView


class RepositoryPipelinesView(RepositoryPageView):
    """URL: /<owner>/<slug>/pipelines/  (placeholder page)"""

    template_name = "repository/pipelines/index.html"
    active_nav = "pipelines"
