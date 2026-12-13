from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum


class EntryType(StrEnum):
    DIRECTORY = "directory"
    FILE = "file"
    SYMLINK = "symlink"
    # A git submodule: points at a commit in another repository.
    SUBMODULE = "submodule"


@dataclass(frozen=True, slots=True)
class TreeEntry:
    name: str
    # Full path from the repository root, e.g. "src/lib/util.py".
    path: str
    type: EntryType
    # Object id: the blob/tree id, or the commit id for a submodule.
    id: str
    # Git file mode, e.g. 0o100644 (file) or 0o100755 (executable).
    mode: int
    # Size in bytes for files and symlinks; None for directories and
    # submodules (a directory's size would need its whole subtree).
    size: int | None = None

    @property
    def is_directory(self) -> bool:
        return self.type == EntryType.DIRECTORY


@dataclass(frozen=True, slots=True)
class Blob:
    """A file's content at one revision."""

    name: str
    # Full path from the repository root, e.g. "src/lib/util.py".
    path: str
    id: str
    size: int
    mode: int
    is_binary: bool
    # None when the file is larger than the max_size given to get_blob().
    content: bytes | None

    @property
    def is_symlink(self) -> bool:
        # A symlink's content is the path it points to.
        return self.mode == 0o120000

    @property
    def is_too_large(self) -> bool:
        return self.content is None

    @property
    def text(self) -> str:
        """Content decoded as UTF-8; undecodable bytes become U+FFFD."""
        return (self.content or b"").decode("utf-8", errors="replace")


@dataclass(frozen=True, slots=True)
class Branch:
    name: str
    commit_id: str


@dataclass(frozen=True, slots=True)
class Tag:
    name: str
    # The commit the tag points to (annotated tags are peeled).
    commit_id: str


@dataclass(frozen=True, slots=True)
class Commit:
    id: str
    message: str
    author: str
    # Unix timestamp (seconds) of when the commit was made.
    timestamp: int

    @property
    def short_id(self) -> str:
        return self.id[:7]

    @property
    def summary(self) -> str:
        """First line of the message, as shown in commit lists."""
        return self.message.split("\n", 1)[0]

    @property
    def committed_at(self) -> datetime:
        """The commit time as a timezone-aware datetime (UTC)."""
        return datetime.fromtimestamp(self.timestamp, tz=timezone.utc)
