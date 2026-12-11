from django.shortcuts import render
from django.views import View

from gitsap.mixins import RepositoryMixin


class RepositoryWikiView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/wiki/"""

    def get(self, request, **kwargs):
        context = {"active_nav": "wiki"}
        return render(request, "repository/wiki/index.html", context)
