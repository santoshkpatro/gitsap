from django.shortcuts import render
from django.views import View

from gitsap.mixins import RepositoryMixin


class RepositorySettingsView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/settings/"""

    def get(self, request, **kwargs):
        context = {"active_nav": "settings"}
        return render(request, "repository/settings/index.html", context)
