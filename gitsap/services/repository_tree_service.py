"""
A folder of a repository at a branch, tag or commit, with what the source
pages show around it.

    result = RepositoryTreeService.call(
        git_instance=repo.git_instance, path="gitsap/views", branch=request.GET.get("branch")
    )
    if result.success:
        tree = result.value  # dict: entries, revision, branches, tags, readme, ...
    elif result.error.code == "not_a_directory":
        ...  # redirect to the blob page

Error codes: "empty" (no commits on the default branch yet), "not_found"
(unknown branch/tag/commit or path), "invalid" (malformed revision),
"not_a_directory" (the path is a file).
"""

from gitsap.git import NotADirectory, PathNotFound, RevisionNotFound
from gitsap.service import ServiceError
from gitsap.services.repository_revision_service import RepositoryRevisionService


class RepositoryTreeService(RepositoryRevisionService):
    optional = {
        **RepositoryRevisionService.optional,
        # Folder path from the repository root; "" is the root.
        "path": "",
        # Also load the latest commit and the commit count (source page).
        "with_commits": False,
    }

    README_NAMES = ("readme.md", "readme", "readme.txt", "readme.rst")

    def execute(self):
        revision = self.resolve_revision()
        parts = self.split_path(self.path)
        path = "/".join(parts)

        gi = self.git_instance
        entries = self.list_entries(revision, path)

        tree = {
            "revision": revision,
            "path": path,
            "parent_path": "/".join(parts[:-1]),
            "breadcrumbs": self.breadcrumbs(parts),
            "entries": entries,
            "branches": gi.list_branches(),
            "tags": gi.list_tags(),
            "readme": self.find_readme(gi, entries, revision),
        }
        if self.with_commits:
            commits = gi.list_commits(revision=revision["ref"], limit=1)
            tree["last_commit"] = commits[0] if commits else None
            # TODO: cache by commit id (and update on push) once repos grow.
            tree["commit_count"] = gi.count_commits(revision=revision["ref"])
        return tree

    def list_entries(self, revision, path):
        """The folder's entries, or a ServiceError."""
        try:
            return self.git_instance.list_tree(path, revision=revision["ref"])
        except RevisionNotFound:
            # Only the default branch missing at the root means "nothing pushed yet".
            if revision["explicit"] or path:
                raise self.revision_not_found(revision)
            raise ServiceError("This repository is empty.", code="empty")
        except PathNotFound:
            raise ServiceError(f"'{path}' not found.", code="not_found")
        except NotADirectory:
            raise ServiceError(f"'{path}' is a file.", code="not_a_directory")

    def find_readme(self, gi, entries, revision):
        """The folder's README, if it is a text file of sensible size."""
        entry = next(
            (e for e in entries if not e.is_directory and e.name.lower() in self.README_NAMES),
            None,
        )
        if entry is None:
            return None
        blob = gi.get_blob(entry.path, revision=revision["ref"])
        if blob.is_binary or blob.is_too_large:
            return None
        return blob
