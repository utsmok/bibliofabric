"""Client for the INSPIRE ``/literature`` collection."""

from collections.abc import AsyncIterator, Mapping
from typing import Any
from urllib.parse import quote

from bibliofabric import attached_request, validate_model
from bibliofabric._async.resources import _walk_pages
from bibliofabric.exceptions import ConfigurationError
from bibliofabric.paging import Page

from ..dialect import LITERATURE_FORMATS
from ..models import CitationsPage, CitationSummary, LiteratureRecord
from .resources import InspireHepResource


def _check_format(output_format: str) -> None:
    """Raise when ``output_format`` is not one INSPIRE renders."""
    if output_format not in LITERATURE_FORMATS:
        valid = ", ".join(sorted(LITERATURE_FORMATS))
        raise ConfigurationError(
            f"output_format must be one of {valid}, got {output_format!r}."
        )


class LiteratureResource(InspireHepResource[LiteratureRecord]):
    """Client for the ``/literature`` collection.

    Beyond the inherited ``get``, ``search``, ``iterate``, ``collect``,
    ``first``, ``count``, ``exists``, and ``batch_get``, this resource reads
    the DOI and arXiv identifier routes, the alternative citation formats of
    a record, and the citations route.
    """

    path = "literature"
    model = LiteratureRecord

    async def by_doi(self, doi: str) -> LiteratureRecord:
        """Fetch the literature record of a DOI through ``GET /doi/{doi}``.

        A DOI without a literature record raises :class:`NotFoundError`.
        """
        return await self._by_identifier("doi", doi)

    async def by_arxiv(self, arxiv_id: str) -> LiteratureRecord:
        """Fetch the literature record of an arXiv identifier through
        ``GET /arxiv/{arxiv_id}``."""
        return await self._by_identifier("arxiv", arxiv_id)

    async def formatted(
        self,
        id: str | int,
        *,
        output_format: str = "bibtex",
        params: Mapping[str, Any] | None = None,
    ) -> str:
        """Return one literature record in another citation format as text.

        ``output_format`` is one of ``bibtex``, ``latex-eu``, ``latex-us``,
        ``cv``, ``json``, and ``json-expanded``. INSPIRE renders the formats
        only for literature records; the ``cv`` format answers HTML.
        """
        _check_format(output_format)
        query_params: dict[str, Any] = {"format": output_format}
        if params is not None:
            query_params.update(params)
        response = await self._client.request(
            "GET", self._item_path(id), params=query_params
        )
        return response.text

    async def citations(
        self,
        id: str | int,
        *,
        page: int | None = None,
        page_size: int | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[CitationSummary]:
        """Return one page of the records that cite ``id``.

        The citations route wraps its records in ``metadata`` instead of the
        ``hits`` envelope, and reports the citing total as ``citation_count``.
        """
        query_params: dict[str, Any] = dict(params) if params else {}
        if page is not None:
            query_params["page"] = page
        if page_size is not None:
            query_params["size"] = page_size
        response = await self._client.request(
            "GET", f"{self._item_path(id)}/citations", params=query_params
        )
        body = self._client._parse_body(response)
        unwrapped = self._unwrapper.item(body)
        payload = unwrapped.get("metadata", unwrapped)
        summary = validate_model(
            CitationsPage,
            payload,
            request=attached_request(response),
            response=response,
        )
        return Page(
            results=summary.citations,
            total=summary.citation_count,
            page=page,
            meta={"metadata": payload},
        )

    def iterate_citations(
        self, id: str | int, *, limit: int | None = None
    ) -> AsyncIterator[CitationSummary]:
        """Yield the records that cite ``id``, page by page.

        Stops at ``limit`` summaries, when the upstream total runs out, or
        when a page answers no records.
        """
        page_size = 100

        async def fetch_page(
            state: str | None,
        ) -> tuple[list[dict[str, Any]], str | None]:
            number = int(state) if state is not None else 1
            page = await self.citations(id, page=number, page_size=page_size)
            raw = page.meta.get("metadata", {}).get("citations", [])
            total = page.total
            if total is not None and number * page_size >= total:
                return raw, None
            return raw, str(number + 1) if raw else None

        return _walk_pages(fetch_page, _validate_citation, limit=limit)

    async def _by_identifier(self, scheme: str, value: str) -> LiteratureRecord:
        """Fetch one record through the ``/{scheme}/{value}`` identifier route."""
        path = f"{scheme}/{quote(value.strip(), safe='')}"
        response = await self._client.request("GET", path)
        body = self._client._parse_body(response)
        unwrapped = self._unwrapper.item(body)
        return validate_model(
            LiteratureRecord,
            unwrapped,
            request=attached_request(response),
            response=response,
        )


def _validate_citation(record: Any) -> CitationSummary:
    """Validate one raw citation summary; ``None`` entries are absent."""
    return CitationSummary.model_validate(record)


__all__ = ["LiteratureResource"]
