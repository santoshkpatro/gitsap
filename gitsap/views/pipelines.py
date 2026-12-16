from django.shortcuts import render
from django.views import View

from gitsap.mixins import RepositoryMixin


class PipelinesView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/pipelines/"""

    def get(self, request, **kwargs):
        context = {"active_nav": "pipelines"}
        return render(request, "pipelines/index.html", context)
