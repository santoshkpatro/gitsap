from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt

from gitsap.decorators import requires
from gitsap.git import RepositoryNotFound
from gitsap.mixins import RepositoryMixin
from gitsap.scopes import Scope
from gitsap.services.repository_blob_service import RepositoryBlobService
from gitsap.services.repository_tree_service import RepositoryTreeService


class RepositorySourceView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/[?branch=|?tag=|?commit=]"""

    @requires(Scope.source_read)
    def get(self, request, **kwargs):
        try:
            gi = request.repository.git_instance
        except RepositoryNotFound:
            # No git repository on disk yet: same as nothing pushed.
            context = {"active_nav": "source", "is_empty": True}
            return render(request, "repository/source/index.html", context)

        result = RepositoryTreeService.call(
            git_instance=gi,
            branch=request.GET.get("branch"),
            tag=request.GET.get("tag"),
            commit=request.GET.get("commit"),
            with_commits=True,
        )
        if result.success:
            context = {**result.value, "active_nav": "source"}
            return render(request, "repository/source/index.html", context)
        if result.error.code == "empty":
            context = {"active_nav": "source", "is_empty": True}
            return render(request, "repository/source/index.html", context)
        if result.error.code in ("not_found", "invalid"):
            raise Http404(result.error.message)
        raise result.error.exception or result.error


class RepositoryTreeView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/tree/[<path>][?branch=|?tag=|?commit=]"""

    @requires(Scope.source_read)
    def get(self, request, path="", **kwargs):
        try:
            gi = request.repository.git_instance
        except RepositoryNotFound:
            raise Http404

        result = RepositoryTreeService.call(
            git_instance=gi,
            path=path,
            branch=request.GET.get("branch"),
            tag=request.GET.get("tag"),
            commit=request.GET.get("commit"),
        )
        if result.success:
            context = {**result.value, "active_nav": "source"}
            return render(request, "repository/source/tree.html", context)
        if result.error.code == "not_a_directory":
            # A file: show it on the blob page, keeping the query string.
            url = reverse(
                "repository-blob-view",
                kwargs={"owner": kwargs["owner"], "slug": kwargs["slug"], "path": path},
            )
            query = request.GET.urlencode()
            return redirect(f"{url}?{query}" if query else url)
        if result.error.code in ("not_found", "invalid", "empty"):
            raise Http404(result.error.message)
        raise result.error.exception or result.error


class RepositoryBlobView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/blob/<path>[?branch=|?tag=|?commit=]"""

    @requires(Scope.source_read)
    def get(self, request, path, **kwargs):
        try:
            gi = request.repository.git_instance
        except RepositoryNotFound:
            raise Http404

        result = RepositoryBlobService.call(
            git_instance=gi,
            path=path,
            branch=request.GET.get("branch"),
            tag=request.GET.get("tag"),
            commit=request.GET.get("commit"),
        )
        if result.success:
            context = {**result.value, "active_nav": "source"}
            return render(request, "repository/source/blob.html", context)
        if result.error.code == "not_a_file":
            # A folder: show it on the tree page, keeping the query string.
            url = reverse(
                "repository-tree-view",
                kwargs={"owner": kwargs["owner"], "slug": kwargs["slug"], "path": path},
            )
            query = request.GET.urlencode()
            return redirect(f"{url}?{query}" if query else url)
        if result.error.code in ("not_found", "invalid"):
            raise Http404(result.error.message)
        raise result.error.exception or result.error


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
