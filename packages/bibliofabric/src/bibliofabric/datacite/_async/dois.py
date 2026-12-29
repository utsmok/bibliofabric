"""Client for the DataCite ``/dois`` endpoint.

Ported from fetchpdf fetchpdf/retrieval/supplement_graph.py (MIT License, Copyright 2026 Dan Elton).
"""

import logging
from collections.abc import Sequence
from typing import override
from urllib.parse import unquote

import httpx

from bibliofabric import attached_request, validate_model
from bibliofabric.exceptions import ConfigurationError, ValidationError
from bibliofabric.ids import normalize_doi

from ..dialect import (
    DATACITE_MAX_NUMBERED_RESULTS,
    DATACITE_MAX_PAGE_SIZE,
    DATACITE_SORT_OPTIONS,
    dialect_with,
)
from ..models import DataCiteActivity, DataCiteDoi
from .resources import DataCiteDoiResource

logger = logging.getLogger(__name__)

#: Records per page, and pages per walk, of
#: :meth:`DoisResource.by_related_identifier`.
_RELATED_PAGE_SIZE = 100
_RELATED_MAX_PAGES = 5


def _activity_pages(
    body: dict,
    *,
    request: httpx.Request | None,
    response: httpx.Response | None,
) -> int:
    """Return the number of pages to read for one activities body.

    The route reports ``meta.total`` (the envelope fixtures carry no
    ``totalPages``), and each page holds :data:`DATACITE_MAX_PAGE_SIZE`
    records. Numbered paging stops at :data:`DATACITE_MAX_NUMBERED_RESULTS`
    records, so the count is capped at 10 pages.
    """
    meta = body.get("meta")
    total = meta.get("total") if isinstance(meta, dict) else None
    if not isinstance(total, int) or isinstance(total, bool):
        raise ValidationError(
            "DataCite answered the activities route without a usable meta.total.",
            raw=body,
            error=ValueError(
                "expected an integer meta.total, got "
                f"{type(total).__name__ if total is not None else 'nothing'}"
            ),
            model_name="DataCiteActivity",
            request=request,
            response=response,
        )
    pages = -(-total // DATACITE_MAX_PAGE_SIZE)
    return min(pages, DATACITE_MAX_NUMBERED_RESULTS // DATACITE_MAX_PAGE_SIZE)


def _reverse_query(doi: str) -> str:
    """Return the query for the records whose ``relatedIdentifiers`` name ``doi``.

    Depositors store the article as a bare DOI or as its ``https://doi.org/``
    URL (Mendeley Data stores the URL), and a quoted value matches one
    spelling only, so the query asks for both.
    """
    quoted = doi.replace("\\", "\\\\").replace('"', '\\"')
    return (
        "relatedIdentifiers.relatedIdentifier:("
        f'"{quoted}" OR "https://doi.org/{quoted}")'
    )


def _names(
    record: DataCiteDoi, doi: str, relation_types: frozenset[str] | None
) -> bool:
    """Whether one ``relatedIdentifiers`` entry of ``record`` names ``doi``.

    With ``relation_types``, only an entry of one of those relation types
    counts. The entry may spell the DOI either way.
    """
    for entry in record.relatedIdentifiers:
        if entry.relatedIdentifier is None:
            continue
        if normalize_doi(unquote(entry.relatedIdentifier)) != doi:
            continue
        relation = (entry.relationType or "").strip().casefold()
        if relation_types is None or relation in relation_types:
            return True
    return False


class DoisResource(DataCiteDoiResource[DataCiteDoi]):
    """Client for the ``/dois`` endpoint.

    Generic operations (``get``, ``exists``, ``search``, ``iterate``,
    ``collect``, ``first``, ``count``) come from
    :class:`bibliofabric.Resource`. ``iterate()`` walks with
    ``page[cursor]`` so it can pass the 10,000-record limit of numbered
    paging; cursor walks always run in ``created`` ascending order.
    """

    path = "dois"
    model = DataCiteDoi
    dialect = dialect_with("fields[dois]")
    _sort_options = DATACITE_SORT_OPTIONS

    async def by_related_identifier(
        self,
        doi: str,
        *,
        max_pages: int = _RELATED_MAX_PAGES,
        relation_types: str | Sequence[str] | None = None,
    ) -> list[DataCiteDoi]:
        """Return the records whose own ``relatedIdentifiers`` name ``doi``.

        An article registered with Crossref has no DataCite record to read
        relations from, so its datasets, software, and supplementary files
        are found from their side: each deposit names the article in its
        ``relatedIdentifiers``, as a bare DOI or as its ``https://doi.org/``
        URL. The search matches one spelling of a quoted value, so the
        query asks for both. One article can appear in many deposits, and
        one deposit can name many articles.

        The method reads numbered pages of 100 records, at most
        ``max_pages`` of them, and stops earlier at the first page that is
        short or that repeats records already seen. It returns one record
        per DOI, in the order of the answers, and logs a warning when
        ``max_pages`` ends a walk that the index reports as longer.
        ``relation_types`` keeps only the records that name ``doi`` with
        one of those relation types, compared without case; a single string
        counts as one type and an empty sequence keeps nothing. A search
        hit alone does not prove that a deposit belongs to the article,
        because a deposit can cite many articles.

        ``doi`` accepts a bare DOI, a ``doi:`` prefix, and a
        ``https://doi.org/`` link. An empty ``doi`` or a ``max_pages``
        below 1 raises ``ConfigurationError`` before a request.
        """
        article = self._normalize_id(doi)
        if not article:
            raise ConfigurationError(
                "DoisResource.by_related_identifier requires a non-empty doi."
            )
        if max_pages < 1:
            raise ConfigurationError(f"max_pages must be at least 1, got {max_pages}.")
        if isinstance(relation_types, str):
            relation_types = [relation_types]
        wanted = (
            None
            if relation_types is None
            else frozenset(value.strip().casefold() for value in relation_types)
        )
        query = _reverse_query(article)
        records: list[DataCiteDoi] = []
        seen: set[str] = set()
        for number in range(1, max_pages + 1):
            page = await self.search(
                query=query, page=number, page_size=_RELATED_PAGE_SIZE
            )
            fresh = 0
            for record in page.results:
                if record.id in seen:
                    continue
                seen.add(record.id)
                fresh += 1
                if wanted is None or _names(record, article, wanted):
                    records.append(record)
            if not fresh or len(page.results) < _RELATED_PAGE_SIZE:
                return records
        # Reaching this line means the last page was full, so more records may exist.
        logger.warning(
            "by_related_identifier(%s) stopped at max_pages=%d after %d records; "
            "the index reports %s in total. Raise max_pages to read the rest.",
            article,
            max_pages,
            len(records),
            page.total,
        )
        return records

    async def activities(self, doi: str) -> list[DataCiteActivity]:
        """Return the provenance activities of one DOI, newest first.

        The route pages like every list route, so the method reads every
        page of up to :data:`DATACITE_MAX_PAGE_SIZE` records. The
        ``links.next`` link of these pages points at the global
        ``/activities`` route, so the method numbers the pages itself from
        ``meta.total`` and stops at the first 10,000 records, the limit of
        numbered paging. A body without a usable ``meta.total`` raises
        ``ValidationError``.
        """
        path = f"{self._item_path(doi)}/activities"
        activities: list[DataCiteActivity] = []
        page = 1
        pages = 1
        while page <= pages:
            response = await self._client.request(
                "GET",
                path,
                params={
                    "page[number]": page,
                    "page[size]": DATACITE_MAX_PAGE_SIZE,
                },
            )
            body = self._client._parse_body(response)
            request = attached_request(response)
            if not isinstance(body, dict):
                raise ValidationError(
                    "DataCite answered the activities route without a JSON object.",
                    raw=body,
                    error=ValueError(
                        f"expected a JSON object, got {type(body).__name__}"
                    ),
                    model_name="DataCiteActivity",
                    request=request,
                    response=response,
                )
            pages = _activity_pages(body, request=request, response=response)
            records = self._client._unwrapper.results(body)
            activities.extend(
                validate_model(
                    DataCiteActivity,
                    record,
                    request=request,
                    response=response,
                )
                for record in records
            )
            page += 1
        return activities


class ActivitiesResource(DataCiteDoiResource[DataCiteActivity]):
    """Client for the global ``/activities`` endpoint.

    For the activities of one DOI, prefer
    :meth:`DoisResource.activities`; this client lists and fetches
    activities across all DOIs. The route accepts ``page[size]``,
    ``page[number]``, and ``page[cursor]``. Without a login its ``id`` and
    ``ids[]`` filters answer nothing, so the client has no typed filter
    model; narrow a search with ``query`` and quote a value that contains
    a slash (``query='"10.5438/0012"'``), because the bare value is a
    400. Fetch one activity with ``get()``.
    """

    path = "activities"
    model = DataCiteActivity
    dialect = dialect_with("fields[activities]")

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the activity id unchanged (uuids, kept verbatim)."""
        return value.strip()


__all__ = ["ActivitiesResource", "DoisResource"]
