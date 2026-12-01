"""Client for the Dryad file endpoints."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any, override
from urllib.parse import quote

from bibliofabric import OnError, unsupported_operation
from bibliofabric._async.resources import _check_on_error
from bibliofabric.exceptions import ConfigurationError, ValidationError
from bibliofabric.paging import Page

from ..models import DryadFile
from .resources import DryadResource


class FilesResource(DryadResource[DryadFile]):
    """Client for the ``/files`` endpoints.

    File ids are the integers in ``_links.self.href`` of a file record;
    the version files list hands them out.
    """

    path = "files"
    model = DryadFile
    batch_size = 0

    search = unsupported_operation("search", use="client.versions.files(version_id)")
    iterate = unsupported_operation("iterate", use="client.versions.files(version_id)")
    collect = unsupported_operation("collect", use="client.versions.files(version_id)")
    first = unsupported_operation("first", use="client.versions.files(version_id)")
    count = unsupported_operation("count", use="client.versions.files(version_id)")

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the bare numeric file id."""
        text = value.strip()
        if not text.isdigit():
            raise ConfigurationError(
                f"{value!r} is not a Dryad file id (expected digits)."
            )
        return text

    async def by_digest(
        self,
        digest: str,
        filters: Mapping[str, Any] | None = None,
        *,
        page: int | None = None,
        page_size: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[DryadFile]:
        """Find every public file that carries a checksum.

        ``digest`` is usually an SHA-256, occasionally an MD5, hex string;
        it travels URL-encoded in the path. The route pages like the other
        list routes.
        """
        _check_on_error(on_error)
        wanted = digest.strip()
        if not wanted or any(char.isspace() for char in wanted) or "/" in wanted:
            raise ConfigurationError(
                f"{digest!r} is not a file digest (expected a hex string)."
            )
        query_params = self._search_params(
            filters=filters, page=page, page_size=page_size, params=params
        )
        response = await self._client.request(
            "GET",
            f"{self.path.rstrip('/')}/digest/{quote(wanted, safe='')}",
            params=query_params,
        )
        body = self._client._parse_body(response)
        return self._page_of(
            body,
            DryadFile,
            page=page,
            on_error=on_error,
            failures=failures,
            response=response,
        )

    async def download(self, id: str | int, dest: Path | str) -> Path:
        """Stream one file to ``dest`` and return the path.

        The route requires a bearer token; without ``client_id`` and
        ``client_secret`` set, the API answers 401 and the client raises.
        """
        return await self._client.download(
            f"{self.path.rstrip('/')}/{self._normalize_id(str(id))}/download",
            dest,
            headers={"Accept": "application/octet-stream"},
        )


__all__ = ["FilesResource"]
