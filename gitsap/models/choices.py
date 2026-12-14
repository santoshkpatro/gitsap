from django.db.models import TextChoices


class RepoBaseRole(TextChoices):
    OWNER = ("owner", "Owner")
    ADMIN = ("admin", "Admin")
    COLLABORATOR = ("collaborator", "Collaborator")
    GUEST = ("guest", "Guest")


class RepositoryVisibility(TextChoices):
    PRIVATE = ("private", "Private")
    PUBLIC = ("public", "Public")


class IssueState(TextChoices):
    OPEN = ("open", "Open")
    CLOSED = ("closed", "Closed")
    DRAFT = ("draft", "Draft")


class PullRequestState(TextChoices):
    OPEN = ("open", "Open")
    CLOSED = ("closed", "Closed")
    DRAFT = ("draft", "Draft")


class ThreadKind(TextChoices):
    PULL_REQUEST = ("pull_request", "Pull Request")
    ISSUE = ("issue", "Issue")


class CommentKind(TextChoices):
    MESSAGE = ("message", "Message")
    ACTION = ("action", "Action")
