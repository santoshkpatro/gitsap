from django.core.cache import cache
from django.db import DatabaseError

from gitsap.conf.defaults import DEFINITIONS
from gitsap.models import SiteSetting

CACHE_KEY = "gitsap:site_settings"


class SiteSettings:
    """
    Reads site settings from the cache (falling back to the database), and
    falls back to the defaults in ``DEFINITIONS`` for keys with no row.

    Values are never kept on this object: every read goes through the cache,
    so a change made by one process is seen by the others once the cache is
    invalidated.
    """

    def _values(self) -> dict:
        data = cache.get(CACHE_KEY)
        if data is None:
            try:
                data = dict(SiteSetting.objects.values_list("key", "value"))
            except DatabaseError:
                # Table not created yet (fresh install, running migrate).
                # Use defaults and don't cache, so real values load later.
                return {}
            cache.set(CACHE_KEY, data, None)
        return data

    def __getattr__(self, name):
        # Only called when normal attribute lookup fails, so it never
        # intercepts methods or private attributes.
        if name not in DEFINITIONS:
            raise AttributeError(f"Unknown site setting: {name}")
        return self._values().get(name, DEFINITIONS[name].default)

    def __setattr__(self, name, value):
        raise AttributeError(
            f"Use site_settings.set({name!r}, value) to change a site setting."
        )

    def __dir__(self):
        return [*DEFINITIONS, "set", "reset"]

    def set(self, name: str, value) -> None:
        definition = self._definition(name)
        if value is None:
            self.reset(name)
            return
        expected = definition.type
        # bool is a subclass of int, so reject True/False for int settings.
        if not isinstance(value, expected) or (
            expected is not bool and isinstance(value, bool)
        ):
            raise TypeError(
                f"{name} must be {expected.__name__}, got {type(value).__name__}"
            )
        if definition.choices is not None and value not in definition.choices:
            raise ValueError(f"{name} must be one of {definition.choices}")
        SiteSetting.objects.update_or_create(key=name, defaults={"value": value})
        cache.delete(CACHE_KEY)

    def reset(self, name: str) -> None:
        """Remove the stored value so the default from DEFINITIONS applies."""
        self._definition(name)
        SiteSetting.objects.filter(key=name).delete()
        cache.delete(CACHE_KEY)

    @staticmethod
    def _definition(name: str):
        try:
            return DEFINITIONS[name]
        except KeyError:
            raise AttributeError(f"Unknown site setting: {name}") from None
