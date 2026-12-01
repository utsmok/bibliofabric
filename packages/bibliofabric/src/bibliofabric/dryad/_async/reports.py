"""Client for the Dryad report endpoints."""

from pathlib import Path
from urllib.parse import quote

from bibliofabric import attached_request
from bibliofabric.exceptions import APIError, ConfigurationError


class ReportsResource:
    """Client for the ``/reports`` endpoints.

    Dryad regenerates a handful of CSV reports on a schedule; ``names``
    lists them and :meth:`download` streams one to disk. The reports are
    plain CSV, so no model wraps them; read the file with ``csv``.
    """

    def __init__(self, client) -> None:
        """Hold the parent client; typed loosely to keep the twin simple."""
        self._client = client

    async def names(self) -> list[str]:
        """Return the report names (``GET /reports``)."""
        response = await self._client.request("GET", "reports")
        body = self._client._parse_body(response)
        if not isinstance(body, dict):
            raise APIError(
                f"The reports route answered {type(body).__name__} instead "
                "of a JSON object.",
                request=attached_request(response),
                response=response,
            )
        links = body.get("_links") or {}
        entries = (links.get("reports") or []) if isinstance(links, dict) else []
        names: list[str] = []
        for entry in entries:
            href = entry.get("href", "") if isinstance(entry, dict) else ""
            name = href.rstrip("/").rsplit("/", 1)[-1]
            if name:
                names.append(name)
        return names

    async def download(self, name: str, dest: Path | str) -> Path:
        """Stream one report as CSV to ``dest`` and return the path.

        ``name`` is a value from :meth:`names`, for example
        ``datasets_with_possible_articles``.
        """
        wanted = name.strip()
        if not wanted or "/" in wanted:
            raise ConfigurationError(f"{name!r} is not a Dryad report name.")
        return await self._client.download(
            f"reports/{quote(wanted, safe='')}",
            dest,
            headers={"Accept": "*/*"},
        )


__all__ = ["ReportsResource"]
