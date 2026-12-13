from django.http import HttpResponse
from django.shortcuts import render
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt

from gitsap.decorators import requires
from gitsap.git import RepositoryNotFound, RevisionNotFound
from gitsap.mixins import RepositoryMixin
from gitsap.scopes import Scope


README_NAMES = ("readme.md", "readme", "readme.txt", "readme.rst")


class RepositorySourceView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/"""

    @requires(Scope.source_read)
    def get(self, request, **kwargs):
        repository = request.repository
        branch = repository.default_branch
        context = {"active_nav": "source", "branch": branch, "is_empty": True}

        try:
            gi = repository.git_instance
            # list_tree/list_commits resolve the default branch; it may not
            # exist yet (no push, or HEAD on another name).
            entries = gi.list_tree(revision=branch)
            commits = gi.list_commits(revision=branch, limit=1)
        except (RepositoryNotFound, RevisionNotFound):
            return render(request, "repository/source/index.html", context)

        if not commits:
            return render(request, "repository/source/index.html", context)

        readme = None
        readme_entry = next(
            (e for e in entries if not e.is_directory and e.name.lower() in README_NAMES),
            None,
        )
        if readme_entry:
            blob = gi.get_blob(readme_entry.path, revision=branch)
            if not blob.is_binary and not blob.is_too_large:
                readme = blob

        context.update(
            {
                "is_empty": False,
                "entries": entries,
                "last_commit": commits[0],
                "branches": gi.list_branches(),
                "tags": gi.list_tags(),
                # TODO: cache by commit id (and update on push) once repos grow.
                "commit_count": gi.count_commits(revision=branch),
                "readme": readme,
            }
        )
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
