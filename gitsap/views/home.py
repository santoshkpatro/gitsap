from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from django.views import View

from gitsap.models import Repository, User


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
