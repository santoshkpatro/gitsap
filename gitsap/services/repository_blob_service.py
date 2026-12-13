"""
A file of a repository at a branch, tag or commit, ready to display.

    result = RepositoryBlobService.call(
        git_instance=repo.git_instance, path="manage.py", branch=request.GET.get("branch")
    )
    if result.success:
        blob = result.value  # dict: blob, lines, display, revision, breadcrumbs, ...
    elif result.error.code == "not_a_file":
        ...  # redirect to the tree page

Error codes: "not_found" (unknown branch/tag/commit or path), "invalid"
(malformed revision), "not_a_file" (the path is a folder).

"display" says how to show the file: "text", "empty", "binary", "too_large"
or "symlink".
"""

from gitsap.git import NotAFile, PathNotFound, RevisionNotFound
from gitsap.service import ServiceError
from gitsap.services.repository_revision_service import RepositoryRevisionService


class RepositoryBlobService(RepositoryRevisionService):
    required = ("git_instance", "path")
    optional = {
        **RepositoryRevisionService.optional,
        # Files larger than this (bytes) are not loaded or shown.
        "max_size": 1_000_000,
    }

    def execute(self):
        revision = self.resolve_revision()
        parts = self.split_path(self.path)
        path = "/".join(parts)
        if not parts:
            raise ServiceError("No file given.", code="not_a_file")

        blob = self.get_blob(revision, path)
        gi = self.git_instance
        lines = self.lines(blob) if self.display(blob) == "text" else []

        return {
            "revision": revision,
            "path": path,
            "parent_path": "/".join(parts[:-1]),
            "breadcrumbs": self.breadcrumbs(parts),
            "branches": gi.list_branches(),
            "tags": gi.list_tags(),
            "blob": blob,
            "display": self.display(blob),
            "lines": lines,
            "line_count": len(lines),
            # The text to show, without the final newline (it would add an
            # empty line after the last line number).
            "content": "\n".join(lines),
        }

    def get_blob(self, revision, path):
        """The file at `path`, or a ServiceError."""
        try:
            return self.git_instance.get_blob(path, revision=revision["ref"], max_size=self.max_size)
        except RevisionNotFound:
            raise self.revision_not_found(revision)
        except PathNotFound:
            raise ServiceError(f"'{path}' not found.", code="not_found")
        except NotAFile:
            raise ServiceError(f"'{path}' is a folder.", code="not_a_file")

    @staticmethod
    def display(blob):
        if blob.is_symlink:
            return "symlink"
        if blob.size == 0:
            return "empty"
        if blob.is_too_large:
            return "too_large"
        if blob.is_binary:
            return "binary"
        return "text"

    @staticmethod
    def lines(blob):
        """The file's lines, without a trailing empty one for a final newline."""
        lines = blob.text.split("\n")
        if lines and lines[-1] == "":
            lines.pop()
        return lines
