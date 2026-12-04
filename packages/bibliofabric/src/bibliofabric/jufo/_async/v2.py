"""Client resources for the JUFO API v2 (``/v2.0/`` routes).

The v2 routes answer the same bare JSON array as v1.1 but page with the
OpenSearch-style ``_size`` and ``_from`` parameters and serve full channel
records: a search hit needs no second request. The upstream silently
ignores unknown query parameters, so unknown filter keys raise here, and it
answers a malformed value (``type=qwerty``, ``min_modified=banana``) with an
empty-bodied HTTP 500, so every filter value is validated client-side. A
search without criteria is allowed and pages the whole database.
"""

import re
from collections.abc import Mapping
from functools import cached_property
from typing import Any, override

from pydantic import BaseModel

from bibliofabric import BaseApiClient, Resource, unsupported_operation
from bibliofabric.exceptions import ConfigurationError, NotFoundError

from ..dialect import (
    JUFO_V2_CHANNEL_PATH,
    JUFO_V2_DIALECT,
    JUFO_V2_SEARCH_PATH,
)
from ..filters import (
    V2_CHANNEL_TYPES,
    require_abbreviation,
    require_isbn_prefix,
    require_issn,
    require_modified_date,
)
from ..models import V2Channel

_V2_CRITERION_PARAMS = frozenset(
    {"name", "title", "issn", "isbn", "abbr", "type", "min_modified", "max_modified"}
)

_URL_TAIL_RE = re.compile(r"(?:https?://\S*/)?(?:kanava|channel)/(\d+)/?$")
_DIGITS_RE = re.compile(r"^\d+$")


class V2Resource[E: BaseModel](Resource[E]):
    """Base for the JUFO v2 resources: validation and guards.

    The v2 search allows criterion-free requests, so unlike the v1.1 base
    this class guards the filter values only.
    """

    dialect = JUFO_V2_DIALECT
    batch_size = 0
    count = unsupported_operation(
        "count",
        use="the JUFO v2 API reports no totals; read len(Page.results) or iterate()",
    )

    @override
    def _build_filter_params(
        self, filters: BaseModel | Mapping[str, Any] | None
    ) -> dict[str, str]:
        """Serialize filters and validate every value before sending.

        The upstream ignores unknown parameters and answers malformed values
        with HTTP 500, so both are rejected here.
        """
        params = super()._build_filter_params(filters)
        unknown = set(params) - _V2_CRITERION_PARAMS
        if unknown:
            raise ConfigurationError(
                f"{type(self).__name__} received unknown search criteria "
                f"{sorted(unknown)}; the JUFO v2 API would silently ignore "
                "them. Use name, title, issn, isbn, abbr, type, min_modified, "
                "or max_modified."
            )
        if "issn" in params:
            params["issn"] = require_issn(params["issn"])
        if "isbn" in params:
            params["isbn"] = require_isbn_prefix(params["isbn"])
        if "abbr" in params:
            params["abbr"] = require_abbreviation(params["abbr"])
        for param in ("name", "title"):
            if param in params:
                value = str(params[param]).strip()
                if not value:
                    raise ConfigurationError(
                        f"{param} filter must be a non-empty name fragment."
                    )
                params[param] = value
        if "type" in params:
            channel_type = str(params["type"]).strip()
            if channel_type not in V2_CHANNEL_TYPES:
                raise ConfigurationError(
                    f"{params['type']!r} is not a valid JUFO v2 channel type "
                    "(expected 'series', 'bookpublisher', or 'conference')."
                )
            params["type"] = channel_type
        for param in ("min_modified", "max_modified"):
            if param in params:
                params[param] = require_modified_date(params[param])
        return params

    @override
    def _search_path(self, query: str | None) -> str:
        """Reject an empty ``query``; the upstream would match nothing."""
        if query is not None and not query.strip():
            raise ConfigurationError("query must be a non-empty name fragment.")
        return self.path


class V2SearchResource(V2Resource[V2Channel]):
    """Paged full-record search across every channel type.

    Every hit carries the whole channel record, license and open-access
    fields included; there is no stub step. ``search()`` without criteria
    pages the whole database, which is a deliberate walk here because the
    route pages and the client can bound it with ``limit=``.
    """

    model = V2Channel
    path = JUFO_V2_SEARCH_PATH

    get = unsupported_operation("get", use="client.v2.channels.get(id)")
    exists = unsupported_operation("exists", use="client.v2.channels.exists(id)")

    async def by_issn(self, issn: str) -> list[V2Channel]:
        """Return the channels that carry the ISSN.

        The ISSN must be in hyphenated form; anything else raises
        :class:`ConfigurationError` before a request leaves the process.
        """
        return (await self.search({"issn": issn})).results

    async def by_isbn_prefix(self, isbn_prefix: str) -> list[V2Channel]:
        """Return the channels registered under an ISBN root prefix.

        The route matches the stored prefixes literally, so the value must
        carry its hyphens (``978-87-7496``, not ``978877496``).
        """
        return (await self.search({"isbn": isbn_prefix})).results

    async def by_abbreviation(self, abbreviation: str) -> list[V2Channel]:
        """Return the channels known under a conference abbreviation."""
        return (await self.search({"abbr": abbreviation})).results


class V2ChannelsResource(V2Resource[V2Channel]):
    """Single-channel route of the v2 API: full records by JUFO id.

    The search methods stay on the search route path and send no ``type``,
    so every channel type matches; :class:`V2SearchFilters` carries the
    cross-type filters including the ``type`` restriction.
    """

    model = V2Channel
    path = JUFO_V2_SEARCH_PATH

    @override
    def _normalize_id(self, value: str | int) -> str:
        """Return the bare digits of a JUFO id.

        ``89817``, ``"89817"``, ``89817`` as ``int``, and a record URL such
        as ``https://jufo-rest.csc.fi/v2.0/channel/89817`` or the v1.1 form
        ``https://jufo-rest.csc.fi/v1.1/kanava/89817`` all become ``89817``.
        """
        text = str(value).strip()
        if _DIGITS_RE.fullmatch(text):
            return text
        match = _URL_TAIL_RE.fullmatch(text)
        if match:
            return match[1]
        raise ConfigurationError(
            f"{value!r} is not a JUFO id; pass the digits or the record URL."
        )

    @override
    def _item_path(self, id: str | int) -> str:
        """Return the single-channel path for the id."""
        return f"{JUFO_V2_CHANNEL_PATH}/{self._normalize_id(str(id))}"

    @override
    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when the channel exists; a miss returns ``False``.

        Uses ``GET`` so the client reads the miss from the status: a missing
        id answers 404 with an empty body, and that surfaces as
        ``NotFoundError``.
        """
        try:
            await self.get(id)
        except NotFoundError:
            return False
        return True


class V2Api:
    """The v2 surface of one JUFO client: paged search and channel records."""

    def __init__(self, client: BaseApiClient) -> None:
        """Store the owning client; the resources share its settings."""
        self._client = client

    @cached_property
    def searches(self) -> V2SearchResource:
        """Paged full-record search across every channel type."""
        return V2SearchResource(self._client)

    @cached_property
    def channels(self) -> V2ChannelsResource:
        """Full channel records by JUFO id, plus cross-type search."""
        return V2ChannelsResource(self._client)


__all__ = [
    "V2Api",
    "V2ChannelsResource",
    "V2SearchResource",
]
