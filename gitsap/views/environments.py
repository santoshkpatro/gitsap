from django.shortcuts import render
from django.views import View

from gitsap.mixins import RepositoryMixin


class EnvironmentsView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/environments/"""

    def get(self, request, **kwargs):
        context = {"active_nav": "environments"}
        return render(request, "environments/index.html", context)
