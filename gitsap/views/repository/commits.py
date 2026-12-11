from django.shortcuts import render
from django.views import View

from gitsap.mixins import RepositoryMixin


class RepositoryCommitsView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/commits/"""

    def get(self, request, **kwargs):
        context = {"active_nav": "commits"}
        return render(request, "repository/commits/index.html", context)
