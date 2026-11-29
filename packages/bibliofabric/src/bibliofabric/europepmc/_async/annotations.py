"""Client for the Europe PMC annotations API."""

from collections.abc import Mapping
from typing import Any

import httpx

from bibliofabric import BaseApiClient, attached_request, validate_model
from bibliofabric.exceptions import APIError, ConfigurationError
from bibliofabric.paging import Page

from ..models import ArticleAnnotations
from .resources import ANNOTATIONS_API_BASE_URL

AnnotationType = str
"""Annotation type values include ``ACC``, ``ACCESSION``, ``CHEBI``, ``CLO``,
``Cheatr``, ``Diseases``, ``EFO``, ``GO_Biological_Process``, ``GO_Cellular_Component``,
``GO_Molecular_Function``, ``MOL``, ``Panther``, ``REACT``, ``Taxonomy``, and
``UNIPROT``; the exact set grows with the annotation providers."""

_JSON_FORMAT = "JSON"


class AnnotationsResource:
    """Client for the ``annotations_api`` endpoints.

    The annotations API lives on the same host as the REST web services but
    under its own base URL (``https://www.ebi.ac.uk/europepmc/annotations_api``);
    requests reuse the HTTP pool, rate limiter, and retry policy of the
    owning client.
    """

    def __init__(self, client: BaseApiClient) -> None:
        """Build the annotations client over an owning :class:`EuropePmcClient`.

        Args:
            client: The owning client; requests reuse its HTTP pool, rate
                limiter, and retry policy.
        """
        self._client = client

    async def by_article_ids(
        self,
        article_ids: str | list[str],
        *,
        annotation_type: str | None = None,
        annotation_sub_type: str | None = None,
        section: str | None = None,
        provider: str | None = None,
    ) -> list[ArticleAnnotations]:
        """Return the annotations of one or more articles.

        Args:
            article_ids: One article id (``"MED:23903748"``) or a list of
                them, comma-joined into the ``articleIds`` parameter.
            annotation_type: Annotation type filter (for example ``"Chemicals"``).
            section: Article section filter (for example ``"Methods"``).

        Returns:
            One record per article, each carrying its annotation list.
        """
        ids = ",".join(article_ids) if isinstance(article_ids, list) else article_ids
        params: dict[str, str] = {"articleIds": ids, "format": _JSON_FORMAT}
        if annotation_type:
            params["type"] = annotation_type
        if annotation_sub_type:
            params["subType"] = annotation_sub_type
        if section:
            params["section"] = section
        if provider:
            params["provider"] = provider
        response = await self._get("/annotationsByArticleIds", params)
        body = self._client._parse_body(response)
        if not isinstance(body, list):
            raise APIError(
                "Europe PMC annotations API answered no annotation list for "
                f"/annotationsByArticleIds (got {body.__class__.__name__}).",
                request=attached_request(response),
                response=response,
            )
        return [
            validate_model(
                ArticleAnnotations,
                record,
                request=attached_request(response),
                response=response,
            )
            for record in body
        ]

    async def by_entity(
        self,
        entity: str,
        *,
        filter_query: str | None = None,
        cursor: float | str | None = None,
        page_size: int | None = None,
    ) -> Page[ArticleAnnotations]:
        """Return the articles annotated with ``entity`` (cursor paged).

        ``cursor`` takes ``next_cursor`` of the previous page; ``None``
        starts at the first page. The API reports exhaustion by repeating a
        cursor of ``-1.0``, which maps to ``next_cursor=None``. Pass
        ``page.next_cursor`` back unchanged; it is a ``str`` here.
        """
        return await self._paged(
            "/annotationsByEntity",
            {"entity": entity, "filter": filter_query},
            cursor,
            page_size,
        )

    async def by_provider(
        self,
        provider: str,
        *,
        filter_query: str | None = None,
        cursor: float | str | None = None,
        page_size: int | None = None,
    ) -> Page[ArticleAnnotations]:
        """Return the annotations of one provider (cursor paged).

        ``provider`` is a provider name such as ``"Europe PMC"``,
        ``"OpenTargets"``, or ``"HES-SO_SIB"``; invalid names answer 400.
        """
        return await self._paged(
            "/annotationsByProvider",
            {"provider": provider, "filter": filter_query},
            cursor,
            page_size,
        )

    async def by_relationship(
        self,
        first_entity: str,
        second_entity: str,
        *,
        filter_query: str | None = None,
        cursor: float | str | None = None,
        page_size: int | None = None,
    ) -> Page[ArticleAnnotations]:
        """Return articles whose annotations relate two entities (cursor paged)."""
        return await self._paged(
            "/annotationsByRelationship",
            {
                "firstEntity": first_entity,
                "secondEntity": second_entity,
                "filter": filter_query,
            },
            cursor,
            page_size,
        )

    async def by_section(
        self,
        *,
        annotation_type: str | None = None,
        annotation_sub_type: str | None = None,
        section: str | None = None,
        filter_query: str | None = None,
        cursor: float | str | None = None,
        page_size: int | None = None,
    ) -> Page[ArticleAnnotations]:
        """Return annotations filtered by type, subtype, and article section.

        This route is large: without filters it covers the whole annotation
        store. Always pass at least ``annotation_type``, ``annotation_sub_type``,
        or ``section``.
        """
        if annotation_type is None and annotation_sub_type is None and section is None:
            raise ConfigurationError(
                "annotations by section needs a type, sub_type, or section filter."
            )
        return await self._paged(
            "/annotationsBySectionAndOrType",
            {
                "type": annotation_type,
                "subType": annotation_sub_type,
                "section": section,
                "filter": filter_query,
            },
            cursor,
            page_size,
        )

    async def _get(self, path: str, params: Mapping[str, Any]) -> httpx.Response:
        """Send one GET against the annotations API base URL."""
        return await self._client.request(
            "GET",
            f"{ANNOTATIONS_API_BASE_URL}{path}",
            params={key: value for key, value in params.items() if value is not None},
        )

    async def _paged(
        self,
        path: str,
        selectors: Mapping[str, str | None],
        cursor: float | str | None,
        page_size: int | None,
    ) -> Page[ArticleAnnotations]:
        """Send one paged annotations query and map the envelope to a page.

        The API reports exhaustion by repeating a cursor of ``-1.0``, which
        maps to ``next_cursor=None``; otherwise ``next_cursor`` is the
        stringified ``nextCursorMark`` to pass back as ``cursor=``.
        """
        params: dict[str, Any] = {**selectors, "format": _JSON_FORMAT}
        if cursor is not None:
            params["cursorMark"] = str(cursor)
        if page_size is not None:
            params["pageSize"] = page_size
        response = await self._get(path, params)
        body = self._client._parse_body(response)
        records = body.get("articles") if isinstance(body, dict) else None
        article_list = records if isinstance(records, list) else []
        results = [
            validate_model(
                ArticleAnnotations,
                record,
                request=attached_request(response),
                response=response,
            )
            for record in article_list
        ]
        next_cursor_mark = (
            body.get("nextCursorMark") if isinstance(body, dict) else None
        )
        exhausted = (
            next_cursor_mark is None
            or not isinstance(next_cursor_mark, (int, float))
            or next_cursor_mark < 0
        )
        return Page(
            results=results,
            next_cursor=None if exhausted else str(next_cursor_mark),
        )


__all__ = ["AnnotationsResource", "AnnotationType"]
