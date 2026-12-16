from django.shortcuts import render
from django.views import View

from gitsap.mixins import RepositoryMixin


class MonitoringView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/monitoring/"""

    def get(self, request, **kwargs):
        context = {"active_nav": "monitoring"}
        return render(request, "monitoring/index.html", context)
