from django.http import HttpResponse
from django.shortcuts import render
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt

from gitsap.decorators import requires
from gitsap.mixins import RepositoryMixin
from gitsap.scopes import Scope


class RepositorySourceView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/"""

    @requires(Scope.source_read)
    def get(self, request, **kwargs):
        context = {"active_nav": "source"}
        return render(request, "repository/source/index.html", context)


class RepositoryTreeView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/tree/<path>"""

    @requires(Scope.source_read)
    def get(self, request, path, **kwargs):
        context = {"active_nav": "source"}
        return render(request, "repository/source/tree.html", context)


class RepositoryBlobView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/blob/<path>"""

    @requires(Scope.source_read)
    def get(self, request, path, **kwargs):
        context = {"active_nav": "source"}
        return render(request, "repository/source/blob.html", context)


class RepositoryArchiveView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/archive.<zip|tar.gz>"""

    @requires(Scope.source_read)
    def get(self, request, format, **kwargs):
        return HttpResponse(status=501)


@method_decorator(csrf_exempt, name="dispatch")
class RepositoryGitHttpView(RepositoryMixin, View):
    """
    URL: /<owner>/<slug>.git[/<action>]
    action: info/refs (GET), git-upload-pack (POST), git-receive-pack (POST)
    """

    @requires(Scope.source_read)
    def get(self, request, action=None, **kwargs):
        return HttpResponse(status=501)

    # git-receive-pack (push) will also need Scope.source_write; check it
    # inside once the action is implemented, as one decorator can't vary
    # by action.
    @requires(Scope.source_read)
    def post(self, request, action=None, **kwargs):
        return HttpResponse(status=501)
