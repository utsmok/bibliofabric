"""Client for the Semantic Scholar patent routes."""

from collections.abc import Mapping, Sequence
from typing import Any, override

from pydantic import BaseModel

from bibliofabric import OnError
from bibliofabric.exceptions import ConfigurationError, ValidationError
from bibliofabric.paging import Page

from ..dialect import SEMANTICSCHOLAR_DIALECT
from ..models import Patent
from .resources import SemanticScholarResource, fetch_list_page


class PatentsResource(SemanticScholarResource[Patent]):
    """Client for the ``/patent`` routes.

    The routes answered without an API key on 2026-11-28. ``get``,
    ``search``, ``iterate``, ``collect``, ``first``, ``count``, and
    ``exists`` come from the resource base; ``select`` names the returned
    fields and travels as the API's ``fields`` parameter, and ``page_size``
    maps to ``limit``. ``batch_get`` is disabled: the API has no patent
    batch route. ``outbound_citations`` answers a different envelope and
    stays its own method.
    """

    path = "patent"
    model = Patent
    batch_size = 0
    id_field = "ucid"
    dialect = SEMANTICSCHOLAR_DIALECT

    @override
    def _search_path(self, query: str | None) -> str:
        return "patent/search"

    @override
    async def search(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[Patent]:
        """Search patents by plain-text query, ranked by BM25 relevance.

        The answer holds ``ucid`` and ``title`` only unless ``select``
        names more. A page holds at most 100 patents, and ``claims`` is
        not served here: ask :meth:`get` for it. ``query`` is required.
        """
        if not (query or "").strip():
            raise ConfigurationError("query must be a non-empty string.")
        return await super().search(
            filters,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def outbound_citations(
        self,
        paper_id: str,
        *,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        offset: int | None = None,
    ) -> Page[Patent]:
        """Return one page of the patents that cite paper ``paper_id``.

        ``paper_id`` takes the paper id forms (``DOI:``, ``CorpusId:``,
        a bare S2 id, and so on). A paper that no patent cites answers
        HTTP 404, which raises :class:`NotFoundError`. ``claims`` is not
        served here; ``page.meta`` carries the envelope's ``total``,
        ``offset``, and ``next`` state.
        """
        normalized = self._normalize_id(paper_id)
        if not normalized:
            raise ConfigurationError(
                "outbound_citations requires a non-empty paper id."
            )
        return await fetch_list_page(
            self._client,
            f"patent/outbound-citations/{normalized}",
            Patent,
            select=select,
            page_size=page_size,
            offset=offset,
        )


__all__ = ["PatentsResource"]
