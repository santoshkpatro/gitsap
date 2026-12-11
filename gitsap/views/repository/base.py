from django.views.generic import TemplateView

from gitsap.mixins import RepositoryMixin


class RepositoryPageView(RepositoryMixin, TemplateView):
    """
    Base for simple repository pages: renders template_name with
    active_nav set, so the matching sidebar item is highlighted.
    """

    active_nav = None

    def get_context_data(self, **kwargs):
        return super().get_context_data(active_nav=self.active_nav, **kwargs)
