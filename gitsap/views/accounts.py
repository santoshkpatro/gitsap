from django.views import View
from django.contrib.auth import login as dj_login, logout as dj_logout
from django.http import HttpResponse, HttpResponseNotModified
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme

from gitsap.forms.login_form import LoginForm
from gitsap.models import Config
from gitsap.services.user_avatar_service import UserAvatarService


class LoginView(View):
    """
    Sign in with a username or email address and a password.

    ?next=<path> is followed after signing in, if it points to this site;
    otherwise the user lands on their dashboard. The form shows even when
    someone is already signed in, so they can sign in as another account.
    """

    template_name = "accounts/login.html"

    def get(self, request, **kwargs):
        return self.render(request, LoginForm(request=request))

    def post(self, request, **kwargs):
        form = LoginForm(request.POST, request=request)
        if not form.is_valid():
            return self.render(request, form, status=422)

        dj_login(request, form.user)
        if not form.cleaned_data["remember"]:
            # Expire the session when the browser closes.
            request.session.set_expiry(0)
        return redirect(self.get_next_url(request))

    def render(self, request, form, status=200):
        context = {
            "form": form,
            "next": request.POST.get("next") or request.GET.get("next", ""),
            "instance_name": Config.load.INSTANCE_NAME,
        }
        return render(request, self.template_name, context, status=status)

    def get_next_url(self, request):
        """?next if it's a safe, same-site URL; else the user's dashboard."""
        next_url = request.POST.get("next") or request.GET.get("next")
        if next_url and url_has_allowed_host_and_scheme(
            next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
        ):
            return next_url
        return reverse("dashboard-view", kwargs={"owner": request.user.username})


class LogoutView(View):
    """Log out on POST only, so a link or prefetch can't sign the user out."""

    def post(self, request, **kwargs):
        dj_logout(request)
        return redirect("login-view")


class AvatarView(View):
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
