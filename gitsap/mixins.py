from django.http import Http404

from gitsap.models import Repository, RepositoryMembership, TeamMembership
from gitsap.models.choices import RepoBaseRole as Role, RepositoryVisibility
from gitsap.scopes import ADMIN, COLLABORATOR, GUEST, OWNER, Scope

# Every scope defined on Scope, including ones no role grants yet.
ALL_SCOPES = frozenset(Scope)

# Lowest to highest; the highest role a user holds wins.
ROLE_RANK = [Role.GUEST, Role.COLLABORATOR, Role.ADMIN, Role.OWNER]

ROLE_SCOPES = {
    Role.GUEST: GUEST,
    Role.COLLABORATOR: COLLABORATOR,
    Role.ADMIN: ADMIN,
    Role.OWNER: OWNER,
}


def get_repository_role(user, repository):
    """Highest role the user holds on the repository, or None."""
    if not user.is_authenticated:
        return None
    if repository.user_id == user.id:
        return Role.OWNER

    roles = list(
        RepositoryMembership.objects.filter(
            repository=repository, user=user
        ).values_list("role", flat=True)
    )
    if repository.team_id:
        roles += TeamMembership.objects.filter(
            team_id=repository.team_id, user=user
        ).values_list("role", flat=True)

    return max(roles, key=ROLE_RANK.index, default=None)


def get_repository_scopes(user, repository):
    """
    Superusers get every scope. Everyone else gets their role's scopes, and
    public repos add the Guest scopes for all visitors. Private repos give
    nothing to non-members.
    """
    if user.is_authenticated and user.is_superuser:
        return set(ALL_SCOPES)

    role = get_repository_role(user, repository)
    scopes = set(ROLE_SCOPES.get(role, set()))

    if repository.visibility == RepositoryVisibility.PUBLIC:
        scopes |= GUEST
    return scopes


class RepositoryMixin:
    """
    Loads the repository from the <owner>/<slug> URL kwargs and works out the
    user's scopes on it. Sets request.repository, self.repository and
    request.scopes.

    It does not check scopes: guard each view method with the @requires
    decorator from gitsap.decorators. It only 404s when the user has no
    access to the repository at all, so private repos stay hidden.
    """

    def dispatch(self, request, *args, **kwargs):
        handle = f"{kwargs['owner']}/{kwargs['slug']}"
        repository = (
            Repository.objects.select_related("user", "team")
            .filter(handle=handle)
            .first()
        )
        if repository is None:
            raise Http404

        scopes = get_repository_scopes(request.user, repository)
        if not scopes:
            # No access at all: don't reveal that a private repo exists.
            raise Http404

        request.repository = self.repository = repository
        request.scopes = scopes
        return super().dispatch(request, *args, **kwargs)
