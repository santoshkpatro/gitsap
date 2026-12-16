from django.urls import path

from gitsap.views.accounts import AccountsAvatarView, AccountsLogoutView

# Included under /-/accounts/ (see gitsap/urls/__init__.py). /login/ is
# an accounts view too, but sits at the top level, so it's routed there.
# fmt: off
urlpatterns = [
    path("logout/", AccountsLogoutView.as_view(), name="accounts-logout-view"),
    path("avatars/<str:username>.svg", AccountsAvatarView.as_view(), name="accounts-avatar-view"),
]
