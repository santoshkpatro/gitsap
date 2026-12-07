class GitRepositoryError(Exception):
    """Base class for errors raised by GitRepository."""


class RepositoryNotFound(GitRepositoryError):
    """No git repository exists at the given path."""


class RevisionNotFound(GitRepositoryError, LookupError):
    """A branch, tag or commit does not exist (or is not a commit)."""


class PathNotFound(GitRepositoryError, LookupError):
    """A file or directory does not exist at the given revision."""


class NotAFile(GitRepositoryError):
    """The path exists but is a directory (or submodule), not a file."""


class NotADirectory(GitRepositoryError):
    """The path exists but is a file (or submodule), not a directory."""
