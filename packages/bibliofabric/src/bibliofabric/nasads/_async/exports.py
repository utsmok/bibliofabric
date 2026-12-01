"""Client for the NASA ADS export endpoints.

The export service turns bibcodes into citation formats. The batch routes
read a JSON body of ``bibcode`` (up to 2,000 codes), an optional ``sort``,
and, for ``csl`` and ``custom``, their format fields; the single-record
routes answer a GET with the export itself.
"""

from collections.abc import Mapping, Sequence
from typing import Any, Literal
from urllib.parse import quote

from bibliofabric import (
    ConfigurationError,
    attached_request,
    unsupported_operation,
)
from bibliofabric.exceptions import validate_model

from ..dialect import MAX_BIBCODES_PER_REQUEST, NASADS_DIALECT
from ..models import ExportResult
from .resources import NasAdsResource

#: Formats served by both the POST batch route and the GET single-record
#: route. ``csl`` and ``custom`` exist only as POST routes with extra
#: required body fields, so they have dedicated methods.
ExportFormat = Literal[
    "bibtex",
    "bibtexabs",
    "ads",
    "endnote",
    "procite",
    "ris",
    "refworks",
    "medlars",
    "aastex",
    "icarus",
    "mnras",
    "soph",
    "dcxml",
    "refxml",
    "refabsxml",
    "votable",
    "rss",
    "ieee",
]
"""A tagged, LaTeX, or XML export format of the ADS export service."""

CslStyle = Literal[
    "aastex",
    "icarus",
    "mnras",
    "soph",
    "aspc",
    "apsj",
    "aasj",
    "ieee",
]
"""Journal style of a CSL export."""

CslOutputFormat = Literal[1, 2, 3]
"""CSL output encoding: 1 Unicode, 2 HTML, 3 LaTeX."""

CslJournalFormat = Literal[1, 2, 3]
"""CSL journal-name style: 1 AASTeX macros, 2 abbreviations, 3 full name."""

EXPORT_FORMATS: tuple[str, ...] = (
    "bibtex",
    "bibtexabs",
    "ads",
    "endnote",
    "procite",
    "ris",
    "refworks",
    "medlars",
    "aastex",
    "icarus",
    "mnras",
    "soph",
    "dcxml",
    "refxml",
    "refabsxml",
    "votable",
    "rss",
    "ieee",
)


def _export_body(
    bibcodes: Sequence[str],
    route: str,
    *,
    sort: str | None,
    extra: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build the JSON body of one export request."""
    if isinstance(bibcodes, str):
        raise ConfigurationError(
            f"exports.{route}() expects a sequence of bibcodes, not a bare string; "
            "pass [bibcode] instead."
        )
    normalized = [bibcode.strip() for bibcode in bibcodes]
    if not normalized or not all(normalized):
        raise ConfigurationError(
            f"exports.{route}() needs at least one non-empty bibcode."
        )
    if len(normalized) > MAX_BIBCODES_PER_REQUEST:
        raise ConfigurationError(
            f"exports.{route}() accepts at most {MAX_BIBCODES_PER_REQUEST} "
            f"bibcodes per request, got {len(normalized)}."
        )
    body: dict[str, Any] = {"bibcode": normalized}
    if sort is not None:
        body["sort"] = sort
    if extra is not None:
        body.update(extra)
    return body


class ExportsResource(NasAdsResource[ExportResult]):
    """Client for the ``export/{format}`` endpoints."""

    path = "export"
    model = ExportResult
    dialect = NASADS_DIALECT

    search = unsupported_operation("search", use="export()")
    iterate = unsupported_operation("iterate", use="export()")
    count = unsupported_operation("count", use="export()")
    collect = unsupported_operation("collect", use="export()")
    first = unsupported_operation("first", use="export()")
    batch_get = unsupported_operation("batch_get", use="export()")
    get = unsupported_operation("get", use="export() or single()")
    exists = unsupported_operation("exists", use="export() or single()")

    async def export(
        self,
        bibcodes: Sequence[str],
        *,
        output_format: ExportFormat = "bibtex",
        sort: str | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> ExportResult:
        """Export bibcodes in one of the tagged, LaTeX, or XML formats.

        ``sort`` uses the search sort grammar, as in ``"first_author asc"``;
        the service sorts by date and then bibcode when it is omitted.
        """
        body = _export_body(bibcodes, "export", sort=sort)
        response = await self._client.request(
            "POST",
            f"{self.path}/{output_format}",
            json=body,
            params=params,
            retry=True,
        )
        parsed = self._client._parse_body(response)
        return validate_model(
            ExportResult, parsed, request=attached_request(response), response=response
        )

    async def csl(
        self,
        bibcodes: Sequence[str],
        *,
        style: CslStyle,
        output_format: CslOutputFormat,
        journal_format: CslJournalFormat | None = None,
        sort: str | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> ExportResult:
        """Export bibcodes in a journal style encoded as Unicode, HTML, or
        LaTeX.

        ``journal_format`` selects the journal-name style and applies to the
        ``aastex``, ``aspc``, and ``aasj`` styles only.
        """
        extra: dict[str, Any] = {"style": style, "format": output_format}
        if journal_format is not None:
            extra["journalformat"] = journal_format
        body = _export_body(bibcodes, "csl", sort=sort, extra=extra)
        response = await self._client.request(
            "POST",
            f"{self.path}/csl",
            json=body,
            params=params,
            retry=True,
        )
        parsed = self._client._parse_body(response)
        return validate_model(
            ExportResult, parsed, request=attached_request(response), response=response
        )

    async def custom(
        self,
        bibcodes: Sequence[str],
        format_string: str,
        *,
        sort: str | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> ExportResult:
        """Export bibcodes through a custom format string of format codes."""
        if not format_string.strip():
            raise ConfigurationError(
                "exports.custom() requires a non-empty format_string."
            )
        body = _export_body(
            bibcodes, "custom", sort=sort, extra={"format": format_string}
        )
        response = await self._client.request(
            "POST",
            f"{self.path}/custom",
            json=body,
            params=params,
            retry=True,
        )
        parsed = self._client._parse_body(response)
        return validate_model(
            ExportResult, parsed, request=attached_request(response), response=response
        )

    async def single(
        self,
        bibcode: str,
        *,
        output_format: ExportFormat = "bibtex",
        params: Mapping[str, Any] | None = None,
    ) -> str:
        """Export one bibcode through the GET route of ``output_format``.

        The route answers with the export itself rather than the
        ``{"msg", "export"}`` object of the batch routes.
        """
        normalized = self._normalize_id(bibcode)
        if not normalized:
            raise ConfigurationError("single() requires a non-empty bibcode.")
        response = await self._client.request(
            "GET",
            f"{self.path}/{output_format}/{quote(normalized, safe='')}",
            params=params,
        )
        # The route serves the export as a JSON string; tolerate a bare text
        # body, which the format code paths have served too.
        try:
            value = response.json()
        except ValueError:
            return response.text
        return value if isinstance(value, str) else response.text


__all__ = [
    "CslJournalFormat",
    "CslOutputFormat",
    "CslStyle",
    "EXPORT_FORMATS",
    "ExportFormat",
    "ExportsResource",
]
