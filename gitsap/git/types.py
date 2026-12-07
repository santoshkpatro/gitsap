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

    @property
    def is_directory(self) -> bool:
        return self.type == EntryType.DIRECTORY


@dataclass(frozen=True, slots=True)
class Branch:
    name: str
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
