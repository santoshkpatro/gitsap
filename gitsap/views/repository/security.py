from django.shortcuts import render
from django.views import View

from gitsap.mixins import RepositoryMixin


class RepositorySecurityView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/security/"""

    def get(self, request, **kwargs):
        context = {"active_nav": "security"}
        return render(request, "repository/security/index.html", context)
