from django.views import View
from django.contrib.auth import login as dj_login, logout as dj_logout
from django.shortcuts import redirect, render


class AccountsLoginView(View):
    def get(self, request, **kwargs):
        return render(request, "accounts/login.html")


class AccountsLogoutView(View):
    """Log out on POST only, so a link or prefetch can't sign the user out."""

    def post(self, request, **kwargs):
        dj_logout(request)
        return redirect("accounts-login-view")
