"""Client for the CORE outputs endpoints."""

from pathlib import Path

from bibliofabric import OnError, validate_model
from bibliofabric._async.resources import attached_request
from bibliofabric.exceptions import ValidationError

from ..models import Output, OutputStats
from .dialect import CoreResource


class OutputsResource(CoreResource[Output]):
    """Client for the ``/outputs`` endpoints and the outputs search."""

    path = "outputs"
    model = Output
    entity_type = "outputs"

    async def stats(self, id: str | int) -> OutputStats:
        """Return the harvest dates of one output."""
        response = await self._client.request(
            "GET", f"{self.path.rstrip('/')}/{self._normalize_id(str(id))}/stats"
        )
        return validate_model(
            OutputStats,
            self._client._parse_body(response),
            request=attached_request(response),
            response=response,
        )

    async def history(
        self,
        id: str | int,
        *,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
    ) -> list[Output]:
        """Return the harvested OAI-PMH record versions of one output.

        The published document describes the route both as a list and as a
        single Output, so either answer shape validates.
        """
        response = await self._client.request(
            "GET", f"{self.path.rstrip('/')}/{self._normalize_id(str(id))}/history"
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

    async def raw(self, id: str | int, dest: Path | str) -> Path:
        """Save the raw harvested XML record of one output to ``dest``."""
        return await self._client.download(
            f"{self.path.rstrip('/')}/{self._normalize_id(str(id))}/raw",
            dest,
        )

    async def download(
        self,
        id: str | int,
        dest: Path | str,
        *,
        output_format: str | None = None,
    ) -> Path:
        """Download the file of one output to ``dest`` and return the path.

        ``output_format`` takes the formats the download route serves, for
        example ``pdf`` or ``tei``.
        """
        suffix = f"?format={output_format}" if output_format else ""
        return await self._client.download(
            f"{self.path.rstrip('/')}/{self._normalize_id(str(id))}/download{suffix}",
            dest,
        )


__all__ = ["OutputsResource"]
