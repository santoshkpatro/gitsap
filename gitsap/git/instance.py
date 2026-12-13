import tarfile
import time
import zipfile
from io import BytesIO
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
from gitsap.git.types import Blob, Branch, Commit, EntryType, Tag, TreeEntry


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

    def list_tags(self) -> list[Tag]:
        """Tags that point at a commit, newest version first by name (v2 before v1)."""
        tags = []
        for ref in self.repo.references.iterator(pygit2.GIT_REFERENCES_TAGS):
            try:
                commit = ref.peel(pygit2.Commit)
            except (pygit2.InvalidSpecError, ValueError):
                continue  # a tag on a tree or blob: nothing to browse
            tags.append(Tag(name=ref.shorthand, commit_id=str(commit.id)))
        return sorted(tags, key=lambda tag: tag.name, reverse=True)

    def get_branch(self, name: str | None = None) -> Branch:
        name = name or self.default_branch
        branch = self.repo.branches.local.get(name)
        if branch is None:
            raise RevisionNotFound(f"Branch '{name}' not found")
        return Branch(name=branch.shorthand, commit_id=str(branch.target))

    def count_commits(self, revision: str | None = None) -> int:
        """
        Number of commits reachable from `revision` (default branch if not
        given). Walks the whole history, so it grows with the repository.
        """
        if revision is None and self.is_empty:
            return 0
        start = self._resolve_commit(revision)
        # No sorting: the count is the same and the walk is cheapest.
        walker = self.repo.walk(start.id, pygit2.enums.SortMode.NONE)
        return sum(1 for _ in walker)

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

    def get_blob(
        self,
        path: str,
        revision: str | None = None,
        max_size: int = 1_000_000,
    ) -> Blob:
        """
        A file with its metadata. Content is only loaded if the file is at
        most `max_size` bytes; otherwise Blob.content is None.
        """
        commit = self._resolve_commit(revision)
        node = self._resolve_path(commit, path)
        if not isinstance(node, pygit2.Blob):
            raise NotAFile(f"'{path}' is not a file")

        parts = self._normalize_path(path)
        return Blob(
            name=parts[-1],
            path="/".join(parts),
            id=str(node.id),
            size=node.size,
            mode=node.filemode,
            is_binary=node.is_binary,
            content=node.data if node.size <= max_size else None,
        )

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
        entries = []
        for entry in tree:
            entry_type = self._entry_type(entry.filemode)
            size = None
            if entry_type in (EntryType.FILE, EntryType.SYMLINK):
                # Reads only the object header, not the file content.
                _, size = self.repo.odb.read_header(entry.id)
            entries.append(
                TreeEntry(
                    name=entry.name,
                    path=f"{base}/{entry.name}" if base else entry.name,
                    type=entry_type,
                    id=str(entry.id),
                    mode=entry.filemode,
                    size=size,
                )
            )
        entries.sort(key=lambda e: (not e.is_directory, e.name.lower()))
        return entries

    def write_archive(
        self,
        fileobj,
        revision: str | None = None,
        format: str = "zip",
        prefix: str = "",
    ) -> None:
        """
        Write every file at `revision` into `fileobj` as a "zip" or "tar.gz"
        archive, each path starting with `prefix` (e.g. "api-main/").
        Timestamps are the commit's time, so the same commit always gives
        the same file listing. Submodules are left out, as `git archive` does.
        """
        if format not in ("zip", "tar.gz"):
            raise ValueError(f"Unknown archive format '{format}'")
        commit = self._resolve_commit(revision)
        mtime = commit.commit_time

        if format == "zip":
            # ZIP can't store dates before 1980.
            date_time = time.gmtime(max(mtime, 315532800))[:6]
            with zipfile.ZipFile(fileobj, "w", zipfile.ZIP_DEFLATED) as archive:
                for path, mode, data in self._walk_blobs(commit.tree, prefix):
                    info = zipfile.ZipInfo(path, date_time=date_time)
                    info.create_system = 3  # Unix, so the mode below is honoured
                    info.external_attr = (0o120777 if mode == pygit2.GIT_FILEMODE_LINK else mode) << 16
                    info.compress_type = zipfile.ZIP_DEFLATED
                    archive.writestr(info, data)
        else:
            with tarfile.open(fileobj=fileobj, mode="w:gz") as archive:
                for path, mode, data in self._walk_blobs(commit.tree, prefix):
                    info = tarfile.TarInfo(path)
                    info.mtime = mtime
                    if mode == pygit2.GIT_FILEMODE_LINK:
                        info.type = tarfile.SYMTYPE
                        info.linkname = data.decode("utf-8", errors="replace")
                        archive.addfile(info)
                    else:
                        info.mode = 0o755 if mode == pygit2.GIT_FILEMODE_BLOB_EXECUTABLE else 0o644
                        info.size = len(data)
                        archive.addfile(info, BytesIO(data))

    def _walk_blobs(self, tree, prefix: str):
        """Yield (path, filemode, content) for every file and symlink, depth first."""
        for entry in tree:
            path = prefix + entry.name
            if entry.filemode == pygit2.GIT_FILEMODE_TREE:
                yield from self._walk_blobs(self.repo[entry.id], path + "/")
            elif entry.filemode == pygit2.GIT_FILEMODE_COMMIT:
                continue  # submodule: its content lives in another repository
            else:
                yield path, entry.filemode, self.repo[entry.id].data

    @staticmethod
    def _entry_type(filemode: int) -> EntryType:
        if filemode == pygit2.GIT_FILEMODE_TREE:
            return EntryType.DIRECTORY
        if filemode == pygit2.GIT_FILEMODE_LINK:
            return EntryType.SYMLINK
        if filemode == pygit2.GIT_FILEMODE_COMMIT:
            return EntryType.SUBMODULE
        return EntryType.FILE
