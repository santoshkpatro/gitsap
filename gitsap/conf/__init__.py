"""
Runtime site settings, stored in the ``site_settings`` table.

    from gitsap.conf import site_settings

    if site_settings.ALLOW_REGISTRATION:
        ...
    site_settings.set("ALLOW_REGISTRATION", False)
    site_settings.reset("ALLOW_REGISTRATION")  # back to the default

Read values inside functions or views, never at import time: a module-level
read captures the value once and never sees later changes.
"""

from django.utils.functional import LazyObject


class LazySiteSettings(LazyObject):
    def _setup(self):
        # Imported here, not at module top, so importing gitsap.conf from
        # models or signals doesn't cause circular imports.
        from gitsap.conf.site import SiteSettings

        self._wrapped = SiteSettings()


site_settings = LazySiteSettings()
