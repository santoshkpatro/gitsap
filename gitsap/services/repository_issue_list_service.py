from django.core.paginator import Paginator
from django.db.models import Count, Q

from gitsap.models import Issue
from gitsap.models.choices import IssueState
from gitsap.service import Service


class RepositoryIssueListService(Service):
    """
    One page of a repository's issues, filtered by state and search text.

        result = RepositoryIssueListService.call(repository=repo, state="open", q="login")
        result.value["page"]  # a Django Page of issues
    """

    required = ("repository",)
    optional = {"state": "open", "q": "", "sort": "newest", "page": 1}
    atomic = False

    PER_PAGE = 25
    STATES = ("open", "closed")
    SORTS = {
        "newest": ("Newest", "-number"),
        "oldest": ("Oldest", "number"),
        "updated": ("Recently updated", "-updated_at"),
        "comments": ("Most commented", "-thread__total_comments"),
    }

    def execute(self):
        state = self.state if self.state in self.STATES else "open"
        sort = self.sort if self.sort in self.SORTS else "newest"
        q = (self.q or "").strip()

        issues = self.search(Issue.objects.filter(repository=self.repository), q)
        counts = issues.aggregate(
            open=Count("id", filter=Q(state=IssueState.OPEN)),
            closed=Count("id", filter=Q(state=IssueState.CLOSED)),
        )

        issues = (
            issues.filter(state=state)
            .select_related("author", "thread")
            .prefetch_related("assignees")
            .order_by(self.SORTS[sort][1], "-number")
        )
        page = Paginator(issues, self.PER_PAGE).get_page(self.page)

        return {
            "page": page,
            "issues": page.object_list,
            "state": state,
            "sort": sort,
            "sort_label": self.SORTS[sort][0],
            "sorts": [{"key": key, "label": label} for key, (label, _) in self.SORTS.items()],
            "q": q,
            "open_count": counts["open"],
            "closed_count": counts["closed"],
        }

    def search(self, issues, q):
        """Match the summary, or an issue number written as 12 or #12."""
        if not q:
            return issues
        condition = Q(summary__icontains=q)
        number = q.removeprefix("#")
        if number.isdigit():
            condition |= Q(number=int(number))
        return issues.filter(condition)
