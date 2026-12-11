import re
import tempfile
from urllib.parse import urlencode

from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views import View

from gitsap.git import (
    EntryType,
    NotADirectory,
    NotAFile,
    PathNotFound,
    RepositoryNotFound,
    RevisionNotFound,
)
from gitsap.mixins import RepositoryMixin


class RepositorySourceView(RepositoryMixin, View):
    """
    The repository's home page: root listing, clone URLs, About and README.

    URL:   /<owner>/<slug>/
    Query: ?revision=<branch, tag or commit>  (default: the default branch)
    """

    # Checked in this order, case-insensitively, among the root's files.
    readme_names = ("README.md", "README.markdown", "README.txt", "README")
    max_readme_size = 500_000  # 500 KB

    def get(self, request, **kwargs):
        repository = request.repository
        revision = request.GET.get("revision") or repository.default_branch

        try:
            git = repository.git
        except RepositoryNotFound:
            raise Http404("Repository storage not found")

        context = {
            "active_nav": "source",
            "revision": revision,
            "is_empty": git.is_empty,
            "about_url": _safe_url(repository.url),
            "clone_urls": [
                ("https", "HTTPS", repository.https_url),
                ("ssh", "SSH", repository.ssh_url),
            ],
        }

        if not git.is_empty:
            try:
                entries = git.list_tree("", revision=revision)
                latest_commit = git.list_commits(revision, limit=1)[0]
            except (RevisionNotFound, PathNotFound):
                raise Http404("Branch not found")
            context.update(
                _revision_context(git, revision),
                path="",
                entries=entries,
                latest_commit=latest_commit,
                readme=self.find_readme(git, revision, entries),
            )

        return render(request, "repository/source/index.html", context)

    def find_readme(self, git, revision, entries):
        files = {e.name.lower(): e for e in entries if e.type == EntryType.FILE}
        for name in self.readme_names:
            entry = files.get(name.lower())
            if entry is None:
                continue
            blob = git.get_blob(entry.path, revision=revision, max_size=self.max_readme_size)
            if not blob.is_binary and not blob.is_too_large:
                return blob
        return None


class RepositoryTreeView(RepositoryMixin, View):
    """
    File and folder listing of one folder.

    URL:   /<owner>/<slug>/tree/<path>
    Query: ?revision=<branch, tag or commit>  (default: the default branch)
    """

    def get(self, request, owner, slug, path=""):
        repository = request.repository
        revision = request.GET.get("revision") or repository.default_branch
        path = path.strip("/")

        try:
            git = repository.git
        except RepositoryNotFound:
            raise Http404("Repository storage not found")
        if git.is_empty:
            raise Http404("Repository is empty")

        try:
            entries = git.list_tree(path, revision=revision)
            latest_commit = git.list_commits(revision, limit=1)[0]
        except NotADirectory:
            # /tree/README.md is a file: show it in the file view.
            url = reverse("repository-blob-view", kwargs={"owner": owner, "slug": slug, "path": path})
            return redirect(f"{url}?{urlencode({'revision': revision})}")
        except (RevisionNotFound, PathNotFound):
            raise Http404("Branch or folder not found")

        context = {
            **_revision_context(git, revision),
            "active_nav": "source",
            "path": path,
            "breadcrumbs": _breadcrumbs(path),
            "parent_path": path.rpartition("/")[0],
            "entries": entries,
            "latest_commit": latest_commit,
        }
        return render(request, "repository/source/tree.html", context)


class RepositoryBlobView(RepositoryMixin, View):
    """
    One file's content with line numbers.

    URL:   /<owner>/<slug>/blob/<path>
    Query: ?revision=<branch, tag or commit>  (default: the default branch)
    """

    # Larger files aren't loaded or rendered.
    max_display_size = 1_000_000  # 1 MB

    def get(self, request, owner, slug, path):
        repository = request.repository
        revision = request.GET.get("revision") or repository.default_branch
        path = path.strip("/")

        try:
            git = repository.git
        except RepositoryNotFound:
            raise Http404("Repository storage not found")

        try:
            blob = git.get_blob(path, revision=revision, max_size=self.max_display_size)
        except (RevisionNotFound, PathNotFound, NotAFile):
            # NotAFile: a folder or submodule. Not redirected to the tree view,
            # since the tree view redirects files here (a submodule would loop).
            raise Http404("File not found")

        lines = []
        if not blob.is_binary and not blob.is_too_large:
            lines = blob.text.split("\n")
            if lines and lines[-1] == "":
                lines.pop()  # trailing newline isn't an extra line
            lines = [line.removesuffix("\r") for line in lines]

        context = {
            **_revision_context(git, revision),
            "active_nav": "source",
            "path": path,
            "breadcrumbs": _breadcrumbs(path),
            "blob": blob,
            "lines": lines,
        }
        return render(request, "repository/source/blob.html", context)


class RepositoryArchiveView(RepositoryMixin, View):
    """
    Download the files at a revision as a ZIP or tar.gz archive.

    URL: /<owner>/<slug>/archive.zip  or  /<owner>/<slug>/archive.tar.gz
    """

    content_types = {"zip": "application/zip", "tar.gz": "application/gzip"}

    def get(self, request, owner, slug, format):
        repository = request.repository
        revision = request.GET.get("revision") or repository.default_branch

        try:
            git = repository.git
        except RepositoryNotFound:
            raise Http404("Repository storage not found")
        if git.is_empty:
            raise Http404("Repository is empty")

        # "api-main", "api-feature-login", "api-v1.0.0": also the top folder.
        name = f"{slug}-{re.sub(r'[^A-Za-z0-9._-]+', '-', revision)}"

        # Kept in memory up to 10 MB, then spilled to a temporary file on disk.
        buffer = tempfile.SpooledTemporaryFile(max_size=10 * 1024 * 1024)
        try:
            git.write_archive(buffer, revision=revision, format=format, prefix=f"{name}/")
        except RevisionNotFound:
            buffer.close()
            raise Http404("Branch or tag not found")
        buffer.seek(0)

        return FileResponse(
            buffer,  # closed by Django once the response is sent
            as_attachment=True,
            filename=f"{name}.{format}",
            content_type=self.content_types[format],
        )


def _revision_context(git, revision: str) -> dict:
    """Branches and tags for the branch/tag picker."""
    branches = git.list_branches()
    tags = git.list_tags()
    revision_is_branch = any(b.name == revision for b in branches)
    return {
        "revision": revision,
        "branches": branches,
        "tags": tags,
        # A commit id is neither; the picker shows it as-is.
        "revision_is_branch": revision_is_branch,
        "revision_is_tag": not revision_is_branch and any(t.name == revision for t in tags),
    }


def _safe_url(url: str | None) -> str | None:
    """Only link http(s) URLs: a stored "javascript:..." must never become a link."""
    if url and url.lower().startswith(("http://", "https://")):
        return url
    return None


def _breadcrumbs(path: str) -> list[tuple[str, str]]:
    """"src/lib/util" → [("src", "src"), ("lib", "src/lib"), ("util", "src/lib/util")]"""
    crumbs = []
    parts = path.split("/") if path else []
    for index, name in enumerate(parts):
        crumbs.append((name, "/".join(parts[: index + 1])))
    return crumbs
