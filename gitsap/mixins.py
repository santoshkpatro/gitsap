from django.http import Http404

from gitsap.models import Repository


class RepositoryMixin:
    """
    Loads the repository from the <owner>/<slug> URL kwargs and sets
    request.repository (and self.repository).
    """

    def dispatch(self, request, *args, **kwargs):
        handle = f"{kwargs['owner']}/{kwargs['slug']}"
        repository = (
            Repository.objects.select_related("user", "team")
            .filter(handle=handle)
            .first()
        )
        if repository is None:
            raise Http404

        request.repository = self.repository = repository
        return super().dispatch(request, *args, **kwargs)
