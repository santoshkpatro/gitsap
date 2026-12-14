from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from gitsap.decorators import requires
from gitsap.forms.issue_form import IssueForm
from gitsap.mixins import RepositoryMixin
from gitsap.models import Comment, Issue, Thread
from gitsap.models.choices import CommentKind, ThreadKind
from gitsap.scopes import Scope
from gitsap.services.repository_issue_list_service import RepositoryIssueListService


class RepositoryIssuesView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/issues/"""

    @requires(Scope.issue_read)
    def get(self, request, **kwargs):
        result = RepositoryIssueListService.call(
            repository=request.repository,
            state=request.GET.get("state", "open"),
            q=request.GET.get("q", ""),
            sort=request.GET.get("sort", "newest"),
            page=request.GET.get("page", 1),
        )
        context = {**result.unwrap(), "active_nav": "issues"}
        return render(request, "repository/issues/index.html", context)



class RepositoryIssueDetailView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/issues/<number>/"""

    @requires(Scope.issue_read)
    def get(self, request, number, **kwargs):
        issue = get_object_or_404(
            Issue.objects.select_related("author", "thread").prefetch_related(
                "assignees"
            ),
            repository=request.repository,
            number=number,
        )
        timeline = list(
            issue.thread.comments.select_related("author").order_by("created_at")
        )

        # Everyone who opened the issue or took part in it, in order of appearance.
        participants = {}
        for user in [issue.author, *(comment.author for comment in timeline)]:
            if user:
                participants.setdefault(user.id, user)

        context = {
            "issue": issue,
            "timeline": timeline,
            "participants": list(participants.values()),
            "active_nav": "issues",
        }
        return render(request, "repository/issues/detail.html", context)

class RepositoryIssueNewView(RepositoryMixin, View):
    """URL: /<owner>/<slug>/issues/new/"""

    template_name = "repository/issues/new.html"

    @requires(Scope.issue_write)
    def get(self, request, **kwargs):
        context = {"active_nav": "issues", "form": IssueForm()}
        return render(request, self.template_name, context)

    @requires(Scope.issue_write)
    def post(self, request, **kwargs):
        form = IssueForm(request.POST)
        if not form.is_valid():
            context = {"active_nav": "issues", "form": form}
            return render(request, self.template_name, context, status=422)

        summary = form.cleaned_data["summary"]
        body = form.cleaned_data["body"]

        with transaction.atomic():
            thread = Thread.objects.create(
                repository=request.repository, kind=ThreadKind.ISSUE
            )
            issue = Issue.objects.create(
                repository=request.repository,
                thread=thread,
                summary=summary,
                author=request.user,
            )
            if body:
                Comment.objects.create(
                    thread=thread,
                    author=request.user,
                    kind=CommentKind.MESSAGE,
                    message_body=body,
                    action_body={},
                )

        messages.success(request, f"Issue #{issue.number} created.")
        return redirect(
            "repository-issue-detail-view",
            owner=kwargs["owner"],
            slug=kwargs["slug"],
            number=issue.number,
        )
