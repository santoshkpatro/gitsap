from django.shortcuts import render
from django.views import View

from gitsap.mixins import RepositoryMixin


class RepositoryCollaboratorsView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/collaborators/"""

    def get(self, request, **kwargs):
        context = {"active_nav": "collaborators"}
        return render(request, "repository/collaborators/index.html", context)
