import re
from datetime import UTC, datetime
from email.utils import format_datetime

_INVALID_LINK_CHAR = re.compile(r'[^\x21-\x7e]|[<>"\\]')


def deprecation_headers(
    *, since: datetime, sunset: datetime | None = None, migration_url: str | None = None
) -> dict[str, str]:
    """Prepare standards-based lifecycle headers at route configuration time."""
    if since.utcoffset() is None:
        raise ValueError("since must include a timezone.")
    since_utc = since.astimezone(UTC)
    seconds = since_utc.replace(microsecond=0).timestamp()
    timestamp = int(seconds)
    headers = {"Deprecation": f"@{timestamp}"}

    if sunset is not None:
        if sunset.utcoffset() is None:
            raise ValueError("sunset must include a timezone.")
        sunset_utc = sunset.astimezone(UTC)
        if sunset_utc < since_utc:
            raise ValueError("sunset must be on or after since.")
        headers["Sunset"] = format_datetime(sunset_utc, usegmt=True)

    if migration_url is not None:
        if not migration_url or _INVALID_LINK_CHAR.search(migration_url):
            raise ValueError("migration_url must be a non-empty ASCII URI reference.")
        headers["Link"] = f'<{migration_url}>; rel="deprecation"'
    return headers
