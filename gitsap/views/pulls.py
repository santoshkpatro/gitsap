from django.shortcuts import render
from django.views import View

from gitsap.mixins import RepositoryMixin


class PullsView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/pulls/"""

    def get(self, request, **kwargs):
        context = {"active_nav": "pulls"}
        return render(request, "pulls/index.html", context)
