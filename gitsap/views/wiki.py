from django.shortcuts import render
from django.views import View

from gitsap.mixins import RepositoryMixin


class WikiView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/wiki/"""

    def get(self, request, **kwargs):
        context = {"active_nav": "wiki"}
        return render(request, "wiki/index.html", context)
