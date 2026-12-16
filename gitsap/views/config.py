from django.contrib import messages
from django.http import Http404
from django.shortcuts import redirect, render
from django.views import View

from gitsap.forms.config_form import ConfigForm
from gitsap.models import Config


class ConfigView(View):
    """
    Edit the site config (the Config model), one tab at a time (see
    ConfigForm.TABS). Saving a tab adds a new Config row with its changes
    (Config.update), so earlier values stay as history.

    Superusers only: everyone else gets a 404, so the page's existence
    isn't revealed. /-/config/ goes to the first tab; an unknown tab is a 404.
    """

    template_name = "config/index.html"

    def dispatch(self, request, *args, **kwargs):
        if not (request.user.is_authenticated and request.user.is_superuser):
            raise Http404
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, tab=None, **kwargs):
        if tab is None:
            return redirect("config-view", tab=ConfigForm.TABS[0]["slug"])
        tab = self.get_tab(tab)
        current = Config.current()
        return self.render(request, ConfigForm(instance=current, tab=tab), current)

    def post(self, request, tab=None, **kwargs):
        tab = self.get_tab(tab)
        current = Config.current()
        form = ConfigForm(request.POST, instance=current, tab=tab)
        if not form.is_valid():
            return self.render(request, form, current, status=422)

        row = Config.update(**form.cleaned_data)
        if row.pk == current.pk:
            messages.info(request, "Nothing changed.")
        else:
            messages.success(request, f"{tab['title']} settings saved.")
        return redirect("config-view", tab=tab["slug"])

    def get_tab(self, slug):
        tab = ConfigForm.get_tab(slug)
        if tab is None:
            raise Http404
        return tab

    def render(self, request, form, current, status=200):
        context = {
            "form": form,
            "tab": form.tab,
            "tabs": ConfigForm.TABS,
            "current": current,
            "versions": Config.objects.count(),
        }
        return render(request, self.template_name, context, status=status)
