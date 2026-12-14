from django import forms

from gitsap.forms.base import Form


class IssueForm(Form):
    summary = forms.CharField(
        max_length=256,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "A short, clear title for the issue",
                "autofocus": True,
            }
        ),
    )
    body = forms.CharField(
        required=False,
        max_length=65536,
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 14,
                "placeholder": "Steps to reproduce, what you expected, what happened…",
            }
        ),
    )
