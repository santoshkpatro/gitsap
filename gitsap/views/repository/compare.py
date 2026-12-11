from django.shortcuts import render
from django.views import View

from gitsap.mixins import RepositoryMixin


class RepositoryCompareView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/compare/"""

    def get(self, request, **kwargs):
        context = {"active_nav": "compare"}
        return render(request, "repository/compare/index.html", context)
