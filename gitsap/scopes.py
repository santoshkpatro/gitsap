from enum import StrEnum, auto


class Scope(StrEnum):
    """auto() makes each value the member's name, e.g. Scope.source_read == "source_read"."""

    source_read = auto()
    source_write = auto()

    issue_read = auto()
    issue_write = auto()
    issue_manage = auto()

    pull_read = auto()
    pull_write = auto()
    pull_manage = auto()


GUEST = {Scope.source_read, Scope.issue_read, Scope.pull_read}
COLLABORATOR = GUEST | {
    Scope.source_write,
    Scope.issue_write,
    Scope.issue_manage,
    Scope.pull_write,
    Scope.pull_manage,
}
ADMIN = COLLABORATOR
OWNER = ADMIN
