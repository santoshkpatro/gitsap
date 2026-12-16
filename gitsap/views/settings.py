from django.shortcuts import render
from django.views import View

from gitsap.mixins import RepositoryMixin


class SettingsView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/settings/"""

    def get(self, request, **kwargs):
        context = {"active_nav": "settings"}
        return render(request, "settings/index.html", context)
