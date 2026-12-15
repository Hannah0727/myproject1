"""Model fields whose upload backend is selected by the active settings module."""

from django.core.files.storage import storages
from django.db import models


class UserUploadsFileField(models.FileField):
    """Store user uploads in the configured backend without migration drift.

    Development uses local media files while production uses Cloudflare R2.  The
    backend itself is deployment configuration, so it must not be recorded in
    schema migrations.
    """

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("storage", storages["user_uploads"])
        super().__init__(*args, **kwargs)

    def deconstruct(self):
        name, path, args, kwargs = super().deconstruct()
        kwargs.pop("storage", None)
        return name, path, args, kwargs
