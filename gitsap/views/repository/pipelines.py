from django.shortcuts import render
from django.views import View

from gitsap.mixins import RepositoryMixin


class RepositoryPipelinesView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/pipelines/"""

    def get(self, request, **kwargs):
        context = {"active_nav": "pipelines"}
        return render(request, "repository/pipelines/index.html", context)
