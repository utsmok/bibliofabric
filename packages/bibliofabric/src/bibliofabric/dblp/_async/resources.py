"""Resource clients for the three DBLP search routes and the record pages."""

import logging
from collections.abc import Mapping, Sequence
from typing import Any, override
from urllib.parse import quote

from bibliofabric import Resource, attached_request, unsupported_operation
from bibliofabric.exceptions import ConfigurationError

from ..dialect import DBLP_DIALECT, record_key
from ..models import Author, Publication, PublicationRecord, Venue
from ..record import parse_record

logger = logging.getLogger(__name__)


class DblpSearchResource[E: Publication | Author | Venue](Resource[E]):
    """Shared base of the three DBLP search resources.

    DBLP has no single-record JSON route for search hits and no batch
    route, so ``get()``, ``exists()``, and ``batch_get()`` stay unsupported;
    the record pages are their own resource (:class:`RecordsResource`).
    """

    dialect = DBLP_DIALECT

    @override
    def _default_params(self) -> dict[str, str]:
        """Return ``format=json``; the API answers XML otherwise."""
        return {"format": "json"}


class PublicationsResource(DblpSearchResource[Publication]):
    """Client for the ``/search/publ/api`` route.

    The route indexes every publication in DBLP. Each hit carries the
    record's DBLP ``key``, which :meth:`bibliofabric.dblp._async.resources.RecordsResource.get`
    uses to fetch the full record page.
    """

    path = "search/publ/api"
    model = Publication

    get = unsupported_operation("get", use="client.records.get(key)")
    exists = unsupported_operation("exists", use="client.records.exists(key)")
    batch_get = unsupported_operation("batch_get", use="client.records.get(key)")


class AuthorsResource(DblpSearchResource[Author]):
    """Client for the ``/search/author/api`` route.

    The route matches person (author and editor) home pages. Each hit
    carries the person's ``url``, whose last two path segments are the
    DBLP person id (``Author.pid``).
    """

    path = "search/author/api"
    model = Author

    get = unsupported_operation("get", use="search()")
    exists = unsupported_operation("exists", use="search()")
    batch_get = unsupported_operation("batch_get", use="search()")


class VenuesResource(DblpSearchResource[Venue]):
    """Client for the ``/search/venue/api`` route.

    The route matches journal and conference home pages. Each hit carries
    the ``url`` of the venue's DBLP listing page.
    """

    path = "search/venue/api"
    model = Venue

    get = unsupported_operation("get", use="search()")
    exists = unsupported_operation("exists", use="search()")
    batch_get = unsupported_operation("batch_get", use="search()")


class RecordsResource(Resource[PublicationRecord]):
    """Client for the per-record XML pages (``/rec/{key}.xml``).

    A record page carries the full publication record: every field the
    search hits carry plus record-only fields such as ``mdate``,
    ``crossref``, ``stream``, and author ORCIDs.
    """

    path = "rec"
    model = PublicationRecord

    search = unsupported_operation("search", use="client.publications.search()")
    iterate = unsupported_operation("iterate", use="client.publications.iterate()")
    collect = unsupported_operation("collect", use="client.publications.collect()")
    first = unsupported_operation("first", use="client.publications.first()")
    count = unsupported_operation("count", use="client.publications.count()")
    batch_get = unsupported_operation(
        "batch_get", use="get() per key; DBLP has no batch record route"
    )

    @override
    def _item_path(self, id: str | int) -> str:
        """Return ``rec/{key}.xml`` for a DBLP key or record URL."""
        return f"rec/{quote(record_key(str(id)), safe='/')}.xml"

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> PublicationRecord:
        """Return one publication by DBLP key from its per-record XML page.

        Accepts the bare key (``journals/biodb/JoshiMKJIS25``) and the
        ``dblp.org/rec/`` URL in its spellings (see
        :func:`bibliofabric.dblp.dialect.record_key`). Raises
        ``NotFoundError`` for an unknown key. DBLP has no field selection,
        so ``select=`` raises ``ConfigurationError``.
        """
        del params
        if select is not None:
            raise ConfigurationError(
                f"{type(self).__name__} does not support select=: DBLP has no "
                "field selection parameter."
            )
        response = await self._client.request("GET", self._item_path(id))
        request = attached_request(response)
        data = parse_record(response.text, request=request, response=response)
        return self._validate(data, request=request, response=response)


__all__ = [
    "AuthorsResource",
    "DblpSearchResource",
    "PublicationsResource",
    "RecordsResource",
    "VenuesResource",
]
