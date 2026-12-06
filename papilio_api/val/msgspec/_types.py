from typing import Annotated, TypeAlias

from msgspec import Meta

from .. import _patterns


def _pattern(pattern: str, *, min_length: int | None = None, max_length: int | None = None) -> Meta:
    # Use a strict end of input in both Python regex and the generated JSON Schema.
    return Meta(
        pattern=pattern.removesuffix("$") + r"(?![\s\S])",
        min_length=min_length,
        max_length=max_length,
    )


Slug: TypeAlias = Annotated[str, _pattern(_patterns.SLUG, min_length=2, max_length=55)]
Color: TypeAlias = Annotated[str, _pattern(_patterns.COLOR)]
Key: TypeAlias = Annotated[str, _pattern(_patterns.KEY, max_length=35)]
Mobile: TypeAlias = Annotated[str, _pattern(_patterns.MOBILE)]
MediaUrl: TypeAlias = Annotated[str, _pattern(_patterns.MEDIA_URL, max_length=255)]
