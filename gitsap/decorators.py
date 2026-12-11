from functools import wraps

from django.http import Http404


def requires(*scopes):
    """
    Require scopes on a view method (the user must hold all of them, else 404):

        @requires(Scope.issue_write)
        def post(self, request, **kwargs): ...

    Relies on request.scopes, set by RepositoryMixin.
    """

    def decorator(method):
        @wraps(method)
        def wrapper(self, request, *args, **kwargs):
            if not set(scopes) <= request.scopes:
                raise Http404
            return method(self, request, *args, **kwargs)

        return wrapper

    return decorator
