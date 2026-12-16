from django.shortcuts import render
from django.views import View

from gitsap.mixins import RepositoryMixin


class CommitsView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/commits/"""

    def get(self, request, **kwargs):
        context = {"active_nav": "commits"}
        return render(request, "commits/index.html", context)
