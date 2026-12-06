"""Shared regex prefixes and bodies. Each engine supplies its end assertion."""

SLUG = r"^[a-z0-9-]+"
COLOR = r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})"
KEY = r"^[a-z_]+"
MOBILE = r"^09[0-9]{9}"
MEDIA_URL = r"^(?:https?://|/)\S+"
