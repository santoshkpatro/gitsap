from itertools import islice
from pathlib import Path, PurePosixPath

import pygit2

from gitsap.git.exceptions import (
    NotADirectory,
    NotAFile,
    PathNotFound,
    RepositoryNotFound,
    RevisionNotFound,
)
from gitsap.git.types import Branch, Commit, EntryType, TreeEntry


class GitInstance:
    def __init__(self, path, default_branch="main"):
        self.path = Path(path)
        self.default_branch = default_branch
        try:
            self.repo = pygit2.Repository(str(self.path))
        except pygit2.GitError as error:
            raise RepositoryNotFound(f"No git repository at {self.path}") from error

    @property
    def is_empty(self) -> bool:
        """True if the repository has no commits yet."""
        # Not repo.is_empty: libgit2 only reports a repo as empty when HEAD
        # points at its built-in default branch name ("master").
        return self.repo.head_is_unborn

    @property
    def head(self):
        """The HEAD reference, or None if the repository has no commits."""
        if self.is_empty:
            return None
        return self.repo.head

    def _resolve_commit(self, revision: str | None) -> pygit2.Commit:
        """Branch, tag (annotated or not), commit id, or other rev → Commit."""
        revision = revision or self.default_branch
        try:
            return self.repo.revparse_single(revision).peel(pygit2.Commit)
        except (KeyError, ValueError, pygit2.GitError, pygit2.InvalidSpecError):
            raise RevisionNotFound(f"Revision '{revision}' not found") from None

    def list_branches(self) -> list[Branch]:
        # Iterating branches.local yields branch names, not pygit2 Branches.
        branches = self.repo.branches.local
        return [
            Branch(name=name, commit_id=str(branches[name].target))
            for name in sorted(branches)
        ]

    def get_branch(self, name: str | None = None) -> Branch:
        name = name or self.default_branch
        branch = self.repo.branches.local.get(name)
        if branch is None:
            raise RevisionNotFound(f"Branch '{name}' not found")
        return Branch(name=branch.shorthand, commit_id=str(branch.target))

    def list_commits(
        self,
        revision: str | None = None,
        limit: int = 20,
    ) -> list[Commit]:
        if limit <= 0:
            return []
        # A new repository has no commits on its default branch yet.
        if revision is None and self.is_empty:
            return []

        start = self._resolve_commit(revision)
        walker = self.repo.walk(start.id, pygit2.enums.SortMode.TIME)

        return [
            Commit(
                id=str(commit.id),
                message=commit.message,
                author=commit.author.name,
                timestamp=commit.commit_time,
            )
            for commit in islice(walker, limit)
        ]

    @staticmethod
    def _normalize_path(path: str) -> tuple[str, ...]:
        # Paths inside git always use "/", regardless of the server's OS.
        return PurePosixPath(path.strip("/")).parts

    def _resolve_path(self, commit: pygit2.Commit, path: str) -> pygit2.Object:
        """The object at `path` in the commit's tree ("" = the root tree)."""
        parts = self._normalize_path(path)
        node = commit.tree
        for index, part in enumerate(parts):
            if not isinstance(node, pygit2.Tree):
                # e.g. "README.md/x": a file in the middle of the path.
                walked = "/".join(parts[:index])
                raise PathNotFound(f"'{path}' not found ('{walked}' is a file)")
            try:
                node = node[part]
            except KeyError:
                raise PathNotFound(f"'{path}' not found") from None
        return node

    def get_file(
        self,
        path: str,
        revision: str | None = None,
    ) -> bytes:
        commit = self._resolve_commit(revision)
        node = self._resolve_path(commit, path)
        if not isinstance(node, pygit2.Blob):
            raise NotAFile(f"'{path}' is not a file")
        return node.data

    def list_tree(
        self,
        path: str = "",
        revision: str | None = None,
    ) -> list[TreeEntry]:
        """
        The entries of the directory at `path` ("" = repository root) at a
        branch, tag or commit (default branch if not given).

        Directories come first, then everything else, each sorted by name
        (case-insensitive), as most git hosting UIs show them.
        """
        # A new repository has no files on its default branch yet.
        if revision is None and self.is_empty:
            return []

        commit = self._resolve_commit(revision)
        tree = self._resolve_path(commit, path)
        if not isinstance(tree, pygit2.Tree):
            raise NotADirectory(f"'{path}' is not a directory")

        base = "/".join(self._normalize_path(path))
        entries = [
            TreeEntry(
                name=entry.name,
                path=f"{base}/{entry.name}" if base else entry.name,
                type=self._entry_type(entry.filemode),
                id=str(entry.id),
                mode=entry.filemode,
            )
            for entry in tree
        ]
        entries.sort(key=lambda e: (not e.is_directory, e.name.lower()))
        return entries

    @staticmethod
    def _entry_type(filemode: int) -> EntryType:
        if filemode == pygit2.GIT_FILEMODE_TREE:
            return EntryType.DIRECTORY
        if filemode == pygit2.GIT_FILEMODE_LINK:
            return EntryType.SYMLINK
        if filemode == pygit2.GIT_FILEMODE_COMMIT:
            return EntryType.SUBMODULE
        return EntryType.FILE
