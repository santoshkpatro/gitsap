from django.views import View
from django.contrib.auth import login as dj_login, logout as dj_logout
from django.http import HttpResponse, HttpResponseNotModified
from django.shortcuts import redirect, render

from gitsap.services.user_avatar_service import UserAvatarService


class AccountsLoginView(View):
    def get(self, request, **kwargs):
        return render(request, "accounts/login.html")


class AccountsLogoutView(View):
    """Log out on POST only, so a link or prefetch can't sign the user out."""

    def post(self, request, **kwargs):
        dj_logout(request)
        return redirect("accounts-login-view")


class AccountsAvatarView(View):
    """
    A user's or team's generated avatar: a thumb in the brand colour, drawn from the name
    (see UserAvatarService).

    URL: /-/accounts/avatars/<username>.svg

    No database query: the picture depends only on the username in the URL, so
    browsers may cache it for a year. (Renaming a user gives them a new URL,
    and so a new picture.)
    """

    def get(self, request, username, **kwargs):
        avatar = UserAvatarService.call(seed=username).unwrap()
        etag = f'"{avatar["etag"]}"'
        if request.headers.get("If-None-Match") == etag:
            return HttpResponseNotModified()

        response = HttpResponse(avatar["svg"], content_type="image/svg+xml")
        response["Cache-Control"] = "public, max-age=31536000, immutable"
        response["ETag"] = etag
        return response
