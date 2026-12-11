from django.shortcuts import render
from django.views import View

from gitsap.mixins import RepositoryMixin


class RepositoryIssuesView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/issues/"""

    def get(self, request, **kwargs):
        context = {"active_nav": "issues"}
        return render(request, "repository/issues/index.html", context)
