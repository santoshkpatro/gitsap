from django.shortcuts import render
from django.views import View

from gitsap.mixins import RepositoryMixin


class SecurityView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/security/"""

    def get(self, request, **kwargs):
        context = {"active_nav": "security"}
        return render(request, "security/index.html", context)
