from django import forms

from gitsap.forms.base import Form


class CommentForm(Form):
    body = forms.CharField(
        max_length=65536,
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 5,
                "placeholder": "Leave a comment",
            }
        ),
    )
