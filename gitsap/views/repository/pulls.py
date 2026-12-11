from django.shortcuts import render
from django.views import View

from gitsap.mixins import RepositoryMixin


class RepositoryPullsView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/pulls/"""

    def get(self, request, **kwargs):
        context = {"active_nav": "pulls"}
        return render(request, "repository/pulls/index.html", context)
