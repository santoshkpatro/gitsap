from django.views import View
from django.contrib.auth import login as dj_login, logout as dj_logout
from django.shortcuts import render


class AccountsLoginView(View):
    def get(self, request, **kwargs):
        return render(request, "accounts/login.html")
