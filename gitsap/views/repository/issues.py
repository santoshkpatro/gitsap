from django.contrib import messages
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views import View

from gitsap.decorators import requires
from gitsap.forms.comment_form import CommentForm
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

    template_name = "repository/issues/detail.html"

    @requires(Scope.issue_read)
    def get(self, request, number, **kwargs):
        issue = self.get_issue(request, number)
        return render(request, self.template_name, self.get_context(request, issue))

    def get_issue(self, request, number):
        return get_object_or_404(
            Issue.objects.select_related("author", "thread").prefetch_related(
                "assignees"
            ),
            repository=request.repository,
            number=number,
        )

    def can_comment(self, request, issue):
        """
        Signed-in users with issue_write can comment. On a locked thread, only
        those who can also manage issues can.
        """
        if not request.user.is_authenticated:
            return False
        if Scope.issue_write not in request.scopes:
            return False
        if issue.thread.locked_at and Scope.issue_manage not in request.scopes:
            return False
        return True

    def get_context(self, request, issue, form=None):
        timeline = list(
            issue.thread.comments.select_related("author").order_by("created_at")
        )

        # Everyone who opened the issue or took part in it, in order of appearance.
        participants = {}
        for user in [issue.author, *(comment.author for comment in timeline)]:
            if user:
                participants.setdefault(user.id, user)

        can_comment = self.can_comment(request, issue)
        return {
            "issue": issue,
            "timeline": timeline,
            "participants": list(participants.values()),
            "can_comment": can_comment,
            "form": (form or CommentForm()) if can_comment else None,
            "active_nav": "issues",
        }


class RepositoryIssueCommentView(RepositoryIssueDetailView):
    """
    URL: /<owner>/<slug>/issues/<number>/comments/ (POST only)

    Adds a comment. Reuses the detail view's lookups, and on a form error
    shows the issue page again with the errors.
    """

    http_method_names = ["post"]

    @requires(Scope.issue_read, Scope.issue_write)
    def post(self, request, number, **kwargs):
        issue = self.get_issue(request, number)
        if not self.can_comment(request, issue):
            raise Http404

        form = CommentForm(request.POST)
        if not form.is_valid():
            context = self.get_context(request, issue, form=form)
            return render(request, self.template_name, context, status=422)

        comment = Comment.objects.create(
            thread=issue.thread,
            author=request.user,
            kind=CommentKind.MESSAGE,
            message_body=form.cleaned_data["body"],
            action_body={},
        )
        url = reverse(
            "repository-issue-detail-view",
            kwargs={"owner": kwargs["owner"], "slug": kwargs["slug"], "number": number},
        )
        return redirect(f"{url}#comment-{comment.id}")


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
