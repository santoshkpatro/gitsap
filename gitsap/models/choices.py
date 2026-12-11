from django.db.models import TextChoices


class TeamMembershipRole(TextChoices):
    OWNER = ("owner", "Owner")
    ADMIN = ("admin", "Admin")
    COLLABORATOR = ("collaborator", "Collaborator")
    GUEST = ("guest", "Guest")


class RepositoryVisibility(TextChoices):
    PRIVATE = ("private", "Private")
    PUBLIC = ("public", "Public")
    INTERNAL = ("internal", "Internal")


class RepositoryMembershipRole(TextChoices):
    OWNER = ("owner", "Owner")
    ADMIN = ("admin", "Admin")
    COLLABORATOR = ("collaborator", "Collaborator")
    GUEST = ("guest", "Guest")


class IssueState(TextChoices):
    OPEN = ("open", "Open")
    CLOSED = ("closed", "Closed")
    DRAFT = ("draft", "Draft")
