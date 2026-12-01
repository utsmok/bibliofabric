"""Client for the CORE works endpoints."""

from pathlib import Path
from xml.etree.ElementTree import Element

from bibliofabric import ConfigurationError, OnError, decode_xml, validate_model
from bibliofabric._async.resources import attached_request
from bibliofabric.exceptions import ValidationError

from ..dialect import WORKS_DOWNLOAD_ACCEPT, WORKS_DOWNLOAD_FORMATS
from ..models import Output, Work, WorkStats
from .dialect import CoreResource


class WorksResource(CoreResource[Work]):
    """Client for the ``/works`` endpoints and the works search."""

    path = "works"
    model = Work
    entity_type = "works"

    async def stats(self, id: str | int) -> WorkStats:
        """Return the harvest dates of one work."""
        response = await self._client.request(
            "GET", f"{self.path.rstrip('/')}/{self._quoted_id(id)}/stats"
        )
        return validate_model(
            WorkStats,
            self._client._parse_body(response),
            request=attached_request(response),
            response=response,
        )

    async def outputs(
        self,
        id: str | int,
        *,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
    ) -> list[Output]:
        """Return the outputs of one work: its version and source instances.

        The published document describes the route both as a list and as a
        single Output, so either answer shape validates.
        """
        response = await self._client.request(
            "GET", f"{self.path.rstrip('/')}/{self._quoted_id(id)}/outputs"
        )
        parsed = self._client._parse_body(response)
        results = self._unwrapper.item(parsed)
        entries = results if isinstance(results, list) else [results]
        return self._validate_children(
            entries,
            Output,
            on_error=on_error,
            failures=failures,
            request=attached_request(response),
            response=response,
        )

    async def tei(self, id: str | int) -> Element:
        """Return the TEI XML of the PDF associated with one work."""
        response = await self._client.request("GET", f"works/tei/{self._quoted_id(id)}")
        return decode_xml(response)

    async def download(
        self,
        id: str | int,
        dest: Path | str,
        *,
        accept: str = "application/pdf",
        output_format: str | None = None,
    ) -> Path:
        """Download the file of one work to ``dest`` and return the path.

        ``accept`` takes ``application/pdf`` or ``application/msword``;
        ``output_format`` takes ``tei``, ``pdf``, ``txt``, or ``raw``.
        """
        if accept not in WORKS_DOWNLOAD_ACCEPT:
            raise ConfigurationError(f"accept must be one of {WORKS_DOWNLOAD_ACCEPT}.")
        if output_format is not None and output_format not in WORKS_DOWNLOAD_FORMATS:
            raise ConfigurationError(
                f"output_format must be one of {WORKS_DOWNLOAD_FORMATS}."
            )
        suffix = f"?format={output_format}" if output_format else ""
        return await self._client.download(
            f"{self.path.rstrip('/')}/{self._quoted_id(id)}/download{suffix}",
            dest,
            headers={"Accept": accept},
        )


__all__ = ["WorksResource"]
