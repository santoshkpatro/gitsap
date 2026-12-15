from django import forms

from gitsap.forms.base import Form
from gitsap.models import User


class IssueAssigneesForm(Form):
    """
    The full list of assignees the issue should have after saving. An empty
    list clears them. Only people who can be assigned are accepted.

        IssueAssigneesForm(request.POST, assignable_users=users)
    """

    MAX_ASSIGNEES = 10

    assignees = forms.ModelMultipleChoiceField(
        queryset=User.objects.none(), required=False
    )

    def __init__(self, *args, assignable_users, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["assignees"].queryset = assignable_users

    def clean_assignees(self):
        assignees = self.cleaned_data["assignees"]
        if len(assignees) > self.MAX_ASSIGNEES:
            raise forms.ValidationError(
                f"An issue can have at most {self.MAX_ASSIGNEES} assignees."
            )
        return assignees
