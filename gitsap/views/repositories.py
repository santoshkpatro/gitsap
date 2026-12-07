from django.http import Http404
from django.shortcuts import render
from django.views import View

from gitsap.git import (
    NotADirectory,
    PathNotFound,
    RepositoryNotFound,
    RevisionNotFound,
)
from gitsap.mixins import RepositoryMixin


class RepositoryCodeView(RepositoryMixin, View):
    """
    File and folder listing, GitHub style.

    Query parameters:
        ref:  branch, tag or commit to show (default: the repository's
              default branch)
        path: folder inside the repository (default: the root)
    """

    def get(self, request, **kwargs):
        repository = request.repository
        revision = request.GET.get("ref") or repository.default_branch
        path = request.GET.get("path", "").strip("/")

        try:
            git = repository.git
        except RepositoryNotFound:
            # The row exists but its folder on disk is missing.
            raise Http404("Repository storage not found")

        context = {
            "active_nav": "code",
            "revision": revision,
            "path": path,
            "is_empty": git.is_empty,
        }

        if not git.is_empty:
            try:
                context["entries"] = git.list_tree(path, revision=revision)
                context["latest_commit"] = git.list_commits(revision, limit=1)[0]
            except (RevisionNotFound, PathNotFound, NotADirectory):
                raise Http404("Branch or folder not found")

            context["branches"] = git.list_branches()
            # A tag or commit id isn't in the branch list; the template shows
            # it as an extra option so the dropdown still reflects the page.
            context["ref_is_branch"] = any(
                branch.name == revision for branch in context["branches"]
            )
            context["breadcrumbs"] = _breadcrumbs(path)
            context["parent_path"] = path.rpartition("/")[0]

        return render(request, "pages/repositories/code.html", context)


def _breadcrumbs(path: str) -> list[tuple[str, str]]:
    """"src/lib/util" → [("src", "src"), ("lib", "src/lib"), ("util", "src/lib/util")]"""
    crumbs = []
    parts = path.split("/") if path else []
    for index, name in enumerate(parts):
        crumbs.append((name, "/".join(parts[: index + 1])))
    return crumbs
