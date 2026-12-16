from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from django.views import View

from gitsap.models import Issue, Repository, User
from gitsap.models.choices import IssueState


class HomeView(LoginRequiredMixin, View):
    """
    The signed-in user's home page: open issues assigned to them, and the
    repositories they can access (owned, member of, or through a team).
    Signed-out visitors are sent to sign in, then back here.

    URL: /
    """

    def get(self, request):
        user = request.user
        repositories = (
            Repository.objects.filter(
                Q(user=user) | Q(members=user) | Q(team__memberships__user=user)
            )
            .select_related("user", "team")
            .distinct()
            .order_by("-updated_at")
        )
        assigned_issues = (
            Issue.objects.filter(assignees=user, state=IssueState.OPEN, repository__in=repositories)
            .select_related("repository", "author")
            .order_by("-updated_at")[:20]
        )
        context = {"repositories": repositories, "assigned_issues": assigned_issues}
        return render(request, "home/index.html", context)


class DashboardView(View):
    """
    A user's dashboard: the repositories they own or are a member of.

    URL: /<owner>/
    """

    def get(self, request, owner):
        owner = get_object_or_404(User, username=owner)
        repositories = (
            Repository.objects.filter(Q(user=owner) | Q(members=owner))
            .select_related("user", "team")
            .distinct()
            .order_by("name")
        )
        context = {"owner": owner, "repositories": repositories}
        return render(request, "home/dashboard.html", context)
