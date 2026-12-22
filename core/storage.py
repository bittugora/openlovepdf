"""Static files storage used in production.

Vendored minified assets (pdf-lib, Bootstrap, ...) reference ``*.map`` source
maps that are not shipped. ``ManifestStaticFilesStorage`` aborts
``collectstatic`` on such references; this subclass leaves missing references
untouched instead of failing the whole deploy.
"""

from django.contrib.staticfiles.storage import ManifestStaticFilesStorage


class ForgivingManifestStaticFilesStorage(ManifestStaticFilesStorage):
    manifest_strict = False

    def hashed_name(self, name, content=None, filename=None):
        try:
            return super().hashed_name(name, content, filename)
        except ValueError:
            return name
