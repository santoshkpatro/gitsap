from django import forms
from django.contrib.auth import authenticate

from gitsap.forms.base import Form
from gitsap.models import Config, User


class LoginForm(Form):
    """
    Sign in with a username or email address and a password.

        form = LoginForm(request.POST, request=request)
        if form.is_valid():
            login(request, form.user)

    Wrong credentials get one generic error, so the form never reveals
    whether a username or email address exists.
    """

    INVALID_LOGIN = "Incorrect username or password."

    login = forms.CharField(
        max_length=254,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "autocomplete": "username",
                "autocapitalize": "none",
                "autofocus": True,
            }
        ),
    )
    password = forms.CharField(
        strip=False,
        widget=forms.PasswordInput(attrs={"class": "form-control", "autocomplete": "current-password"}),
    )
    remember = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={"class": "check"}),
    )

    def __init__(self, *args, request=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.request = request
        self.user = None

    def clean(self):
        cleaned = super().clean()
        login = cleaned.get("login", "").strip()
        password = cleaned.get("password")
        if not login or not password:
            return cleaned

        user = authenticate(self.request, username=self.username_for(login), password=password)
        if user is None:
            raise forms.ValidationError(self.INVALID_LOGIN, code="invalid_login")
        # Only checked after the password is right, so these don't reveal
        # anything about accounts to someone guessing.
        if user.activated_at is None:
            raise forms.ValidationError("This account hasn't been activated yet.", code="inactive")
        # Superusers can always sign in, so turning sign-in off can't lock
        # out the people who can turn it back on.
        if not Config.load.ALLOW_LOGIN and not user.is_superuser:
            raise forms.ValidationError("Sign-in is turned off on this instance.", code="login_disabled")

        self.user = user
        return cleaned

    def username_for(self, login):
        """
        The username to authenticate: the login itself, or, if it looks like
        an email address and matches exactly one account, that account's.
        """
        if "@" not in login:
            return login
        usernames = list(
            User.objects.filter(email_address__iexact=login).values_list("username", flat=True)[:2]
        )
        # Email addresses aren't unique, so only an unambiguous match signs in.
        return usernames[0] if len(usernames) == 1 else login
