"""Resource base shared by the JUFO search resources.

The search route is one PHP script (``etsi.php``) that answers a bare JSON
array, capped at 100 hits, with no paging. Unknown parameters are silently
ignored upstream, so unknown filter keys raise here, and a request with no
search criterion at all would answer the first 100 records of the whole
database, so that also raises before anything is sent.
"""

from collections.abc import Mapping
from typing import Any, ClassVar, override

from pydantic import BaseModel

from bibliofabric import (
    Resource,
    unsupported_operation,
)
from bibliofabric.exceptions import ConfigurationError

from ..dialect import (
    ETSI_PATH,
    JUFO_DIALECT,
    TYPE_BOOK_PUBLISHER,
    TYPE_CONFERENCE,
    TYPE_JOURNAL,
)
from ..filters import (
    TYPE_FILTER_PARAM,
    require_abbreviation,
    require_isbn_prefix,
    require_issn,
)
from ..models import ChannelHit

_CRITERION_PARAMS = frozenset({"nimi", "issn", "isbn", "lyhenne", TYPE_FILTER_PARAM})
_VALID_CHANNEL_TYPES = frozenset({TYPE_JOURNAL, TYPE_BOOK_PUBLISHER, TYPE_CONFERENCE})


class JufoResource[E: BaseModel](Resource[E]):
    """Base client for the JUFO search route: validation and guards.

    ``path`` is the search route for every subclass; single-channel access
    lives on the channels resource only.
    """

    dialect = JUFO_DIALECT
    path = ETSI_PATH
    batch_size = 0
    count = unsupported_operation(
        "count", use="the JUFO API reports no totals; read Page.total or len()"
    )

    #: Value of the ``tyyppi`` parameter sent with every search; ``None``
    #: searches all channel types.
    channel_type: ClassVar[str | None] = None

    @override
    def _default_params(self) -> Mapping[str, Any]:
        if self.channel_type is None:
            return {}
        return {TYPE_FILTER_PARAM: self.channel_type}

    @override
    def _build_filter_params(
        self, filters: BaseModel | Mapping[str, Any] | None
    ) -> dict[str, str]:
        """Serialize filters and check identifier-shaped values.

        The upstream silently ignores misspelled parameters and answers an
        empty array for identifiers that carry no hyphen, so every
        identifier value is validated here.
        """
        params = super()._build_filter_params(filters)
        unknown = set(params) - _CRITERION_PARAMS
        if unknown:
            raise ConfigurationError(
                f"{type(self).__name__} received unknown search criteria "
                f"{sorted(unknown)}; the JUFO API would silently ignore them. "
                "Use nimi (query=), issn, isbn, lyhenne, or tyyppi."
            )
        if "issn" in params:
            params["issn"] = require_issn(params["issn"])
        if "isbn" in params:
            params["isbn"] = require_isbn_prefix(params["isbn"])
        if "lyhenne" in params:
            params["lyhenne"] = require_abbreviation(params["lyhenne"])
        if "nimi" in params:
            nimi = str(params["nimi"]).strip()
            if not nimi:
                raise ConfigurationError(
                    "nimi filter must be a non-empty name fragment."
                )
            params["nimi"] = nimi
        if TYPE_FILTER_PARAM in params:
            channel_type = str(params[TYPE_FILTER_PARAM]).strip()
            if channel_type not in _VALID_CHANNEL_TYPES:
                raise ConfigurationError(
                    f"{params[TYPE_FILTER_PARAM]!r} is not a valid JUFO channel type "
                    "(expected '1', '2', or '3')."
                )
            if self.channel_type is not None and channel_type != self.channel_type:
                raise ConfigurationError(
                    f"{type(self).__name__} is narrowed to tyyppi={self.channel_type!r} "
                    "and cannot be overridden; use client.channels.search() instead."
                )
            params[TYPE_FILTER_PARAM] = channel_type
        return params

    @override
    async def _search_request(
        self,
        query: str | None,
        query_params: Mapping[str, Any],
        *,
        cursor: str | None = None,
    ) -> Any:
        """Reject criterion-free searches before sending.

        The upstream answers a request without any search criterion with the
        first 100 records of the whole database, which is never what a
        caller wants.
        """
        criteria = set(query_params) - {TYPE_FILTER_PARAM}
        if not criteria:
            raise ConfigurationError(
                f"{type(self).__name__} needs at least one search criterion: "
                "pass query= (a name fragment) or a filter, for example "
                "issn=. The JUFO API answers a criterion-free search with "
                "the first 100 records of the whole database."
            )
        return await super()._search_request(query, query_params, cursor=cursor)

    @override
    def _search_path(self, query: str | None) -> str:
        """Reject an empty name fragment; the upstream would match nothing."""
        if query is not None and not query.strip():
            raise ConfigurationError("query must be a non-empty name fragment.")
        return self.path


class JufoSearchResource(JufoResource[ChannelHit]):
    """Search resources: the search route knows no single-channel access."""

    model = ChannelHit
    get = unsupported_operation("get", use="client.channels.get(id)")
    exists = unsupported_operation("exists", use="client.channels.exists(id)")


class JournalsResource(JufoSearchResource):
    """Search route narrowed to journals and series (``tyyppi=1``)."""

    channel_type = TYPE_JOURNAL

    async def by_issn(self, issn: str) -> list[ChannelHit]:
        """Return the journals and series that carry the ISSN.

        The ISSN must be in hyphenated form; anything else raises
        :class:`ConfigurationError` before a request leaves the process.
        """
        return (await self.search({"issn": issn})).results


class BookPublishersResource(JufoSearchResource):
    """Search route narrowed to book publishers (``tyyppi=2``)."""

    channel_type = TYPE_BOOK_PUBLISHER

    async def by_isbn_prefix(self, isbn_prefix: str) -> list[ChannelHit]:
        """Return the book publishers registered under an ISBN prefix.

        The route matches the stored prefixes literally, so the value must
        carry its hyphens (``978-87-7496``, not ``978877496``).
        """
        return (await self.search({"isbn": isbn_prefix})).results


class ConferencesResource(JufoSearchResource):
    """Search route narrowed to conferences (``tyyppi=3``)."""

    channel_type = TYPE_CONFERENCE

    async def by_issn(self, issn: str) -> list[ChannelHit]:
        """Return the conference proceedings that carry the ISSN."""
        return (await self.search({"issn": issn})).results

    async def by_abbreviation(self, abbreviation: str) -> list[ChannelHit]:
        """Return the conferences known under the abbreviation."""
        return (await self.search({"lyhenne": abbreviation})).results


__all__ = [
    "BookPublishersResource",
    "ConferencesResource",
    "JournalsResource",
    "JufoResource",
    "JufoSearchResource",
]
