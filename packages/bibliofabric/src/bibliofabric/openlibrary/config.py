"""Settings for the Open Library client.

Loaded from environment variables prefixed with ``OPENLIBRARY_`` and a
``.env`` file in the working directory. The API needs no credentials.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: Open Library answers 1 request per second for requests without a
#: descriptive ``User-Agent`` and 3 per second for identified requests
#: (application name plus contact address in the ``User-Agent``). The
#: polite default stays on the 1 per second tier even though the client
#: always sends a descriptive ``User-Agent``.
DEFAULT_MAX_REQUESTS_PER_SECOND = 1.0

#: One request in flight at a time; Open Library asks small consumers to
#: serialize.
DEFAULT_MAX_CONCURRENCY = 1

#: The covers service documents its own limits on its host
#: ``covers.openlibrary.org``; bibliofabric paces those requests to one
#: every 2 seconds in the ``covers`` rate class.
DEFAULT_COVERS_REQUESTS_PER_SECOND = 0.5


def _default_rate_limits() -> dict[str, float | None]:
    """Return the per-class request limits: the ``covers`` class."""
    return {"covers": DEFAULT_COVERS_REQUESTS_PER_SECOND}


class OpenLibrarySettings(BaseApiSettings):
    """Open Library client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``rate_limits``,
    ``user_agent``, and ``mailto`` from
    :class:`bibliofabric.config.BaseApiSettings`. Defaults: 1 request per
    second, 1 concurrent request, and a ``covers`` class at one request
    every 2 seconds for the covers service. No credentials exist; set
    ``mailto`` so Open Library can reach you before limiting or blocking.

    Redirects follow by default because the read API redirects
    ``/isbn/{isbn}.json`` to the edition record ``/books/{olid}.json``.
    """

    model_config = SettingsConfigDict(
        env_prefix="OPENLIBRARY_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    follow_redirects: bool = True
    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)
    rate_limits: dict[str, float | None] = Field(default_factory=_default_rate_limits)

    uniform_pace_clears_rate_limits = True


__all__ = [
    "DEFAULT_COVERS_REQUESTS_PER_SECOND",
    "DEFAULT_MAX_CONCURRENCY",
    "DEFAULT_MAX_REQUESTS_PER_SECOND",
    "OpenLibrarySettings",
]
