"""
Base for services that browse a repository at a branch, tag or commit
(RepositoryTreeService, RepositoryBlobService). Subclasses extend `optional`
and call resolve_revision() / breadcrumbs() from execute().
"""

import re
from urllib.parse import urlencode

import pygit2

from gitsap.service import Service, ServiceError


class RepositoryRevisionService(Service):
    required = ("git_instance",)
    optional = {
        # The revision query parameters, as given (None when absent).
        "branch": None,
        "tag": None,
        "commit": None,
    }
    atomic = False  # read-only

    COMMIT_ID = re.compile(r"[0-9a-fA-F]{4,40}")

    def resolve_revision(self):
        """
        The revision from branch / tag / commit (first one given wins), or the
        default branch. "ref" is what GitInstance methods take as `revision`:
        a full ref name or a commit id, so it is never ambiguous.
        """
        for kind, prefix, name in (
            ("branch", "refs/heads/", self.branch),
            ("tag", "refs/tags/", self.tag),
        ):
            if name is not None:
                # Rejects rev syntax like "main^" or "main~2" (git forbids those
                # characters in ref names), so only a real ref name gets through.
                if not pygit2.reference_is_valid_name(prefix + name):
                    raise ServiceError(f"'{name}' is not a valid {kind} name.", code="invalid")
                return self.revision(kind, name, prefix + name, explicit=True)

        if self.commit is not None:
            if not self.COMMIT_ID.fullmatch(self.commit):
                raise ServiceError(f"'{self.commit}' is not a valid commit id.", code="invalid")
            return self.revision("commit", self.commit, self.commit, explicit=True)

        name = self.git_instance.default_branch
        return self.revision("branch", name, f"refs/heads/{name}", explicit=False)

    @staticmethod
    def revision(kind, name, ref, explicit):
        return {
            "kind": kind,  # "branch", "tag" or "commit"
            "name": name,
            "ref": ref,
            # False when none was asked for (the default branch).
            "explicit": explicit,
            # Keeps links on this revision, e.g. "branch=main".
            "query": urlencode({kind: name}),
            "label": name[:7] if kind == "commit" else name,
        }

    @staticmethod
    def split_path(path):
        """"/a//b/" -> ["a", "b"]."""
        return [part for part in path.split("/") if part]

    @staticmethod
    def breadcrumbs(parts):
        """["a", "b", "c"] -> a (a), b (a/b), c (a/b/c)."""
        return [
            {"name": part, "path": "/".join(parts[: index + 1])}
            for index, part in enumerate(parts)
        ]

    @staticmethod
    def revision_not_found(revision):
        return ServiceError(
            f"{revision['kind'].capitalize()} '{revision['name']}' not found.",
            code="not_found",
        )
