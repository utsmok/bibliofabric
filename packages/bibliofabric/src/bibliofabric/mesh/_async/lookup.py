"""Client for the MeSH lookup routes under ``/lookup``.

Every label lookup answers a JSON array of ``{"resource", "label"}`` hits
(an empty array when nothing matches); ``qualifiers()``, ``details()``,
``years()``, and ``labels()`` answer fixed, unpaged lists. The label match
is case-insensitive. ``limit`` accepts at most 50 (a larger value answers
HTTP 400), and ``match`` accepts ``exact`` (the default), ``contains``,
and ``startswith``.
"""

from typing import Any

from bibliofabric import (
    APIError,
    Resource,
    attached_request,
    unsupported_operation,
    validate_model,
)
from bibliofabric.exceptions import ConfigurationError

from ..dialect import LOOKUP_LIMIT_MAX, MESH_DIALECT
from ..ids import normalize_mesh_id
from ..models import DescriptorDetails, LookupHit

#: The matches the lookup routes accept; the API default is ``exact``.
MATCH_MODES = frozenset({"exact", "contains", "startswith"})


def _check_match(match: str) -> str:
    if match not in MATCH_MODES:
        raise ConfigurationError(
            f"match must be one of {sorted(MATCH_MODES)}, got {match!r}."
        )
    return match


def _check_limit(limit: int | None) -> int | None:
    if limit is not None and not 0 < limit <= LOOKUP_LIMIT_MAX:
        raise ConfigurationError(
            f"limit must be between 1 and {LOOKUP_LIMIT_MAX}, got {limit}."
        )
    return limit


def _resource_param(id: str) -> str:
    """Return the full URI form the ``descriptor`` and ``resource`` parameters take."""
    return f"http://id.nlm.nih.gov/mesh/{normalize_mesh_id(id)}"


class LookupResource(Resource[LookupHit]):
    """Client for the lookup routes of the MeSH RDF API.

    The label lookups are ``descriptors()``, ``terms()``, and ``pairs()``;
    ``qualifiers()`` lists the qualifiers a descriptor allows,
    ``details()`` returns the descriptor record overview, ``years()``
    lists the queryable MeSH years, and ``labels()`` reads the labels of
    one resource URI. The routes answer unpaged arrays, so the framework
    paging methods do not apply.
    """

    path = "lookup"
    model = LookupHit
    dialect = MESH_DIALECT
    batch_size = 0
    get = unsupported_operation("get", use="descriptors(), terms(), or pairs()")
    exists = unsupported_operation("exists", use="descriptors(), terms(), or pairs()")
    search = unsupported_operation("search", use="descriptors(), terms(), or pairs()")
    iterate = unsupported_operation("iterate", use="descriptors(), terms(), or pairs()")
    collect = unsupported_operation("collect", use="descriptors(), terms(), or pairs()")
    first = unsupported_operation("first", use="descriptors(), terms(), or pairs()")
    count = unsupported_operation("count", use="descriptors(), terms(), or pairs()")

    async def descriptors(
        self,
        label: str,
        *,
        match: str = "exact",
        year: str | None = None,
        limit: int | None = None,
    ) -> list[LookupHit]:
        """Find descriptors (headings) whose preferred label matches.

        Args:
            label: The label text to match, case-insensitively.
            match: ``exact`` (the API default), ``contains``, or ``startswith``.
            year: Query a past MeSH year (``"2026"``, ``"2025"``, ``"2024"``)
                instead of the current vocabulary; ``client.lookup.years()``
                lists the values the API accepts.
            limit: Cap on hits, 1 to 50 (the API default is 10).

        Returns:
            Hits ordered as the API ranks them; an empty list matches nothing.
        """
        params: dict[str, Any] = {"label": label, "match": _check_match(match)}
        if year is not None:
            params["year"] = year
        if limit is not None:
            params["limit"] = str(_check_limit(limit))
        return await self._list("descriptor", params)

    async def terms(
        self, label: str, *, match: str = "exact", limit: int | None = None
    ) -> list[LookupHit]:
        """Find entry terms (synonyms and variants) whose label matches."""
        params: dict[str, Any] = {"label": label, "match": _check_match(match)}
        if limit is not None:
            params["limit"] = str(_check_limit(limit))
        return await self._list("term", params)

    async def pairs(
        self,
        label: str,
        descriptor: str,
        *,
        match: str = "exact",
        limit: int | None = None,
    ) -> list[LookupHit]:
        """Find descriptor-qualifier pairs (subheadings) for one descriptor.

        ``label`` matches the qualifier label; ``descriptor`` accepts the
        bare id (``"D001249"``) or the full URI. A pair resource id joins
        both ids (``D001249Q000188``) and the label joins both labels
        (``Asthma/drug therapy``).
        """
        params: dict[str, Any] = {
            "label": label,
            "descriptor": _resource_param(descriptor),
            "match": _check_match(match),
        }
        if limit is not None:
            params["limit"] = str(_check_limit(limit))
        return await self._list("pair", params)

    async def qualifiers(self, descriptor: str) -> list[LookupHit]:
        """List the qualifiers (subheadings) the descriptor allows."""
        return await self._list(
            "qualifiers", {"descriptor": _resource_param(descriptor)}
        )

    async def details(
        self, descriptor: str, *, includes: str | None = None
    ) -> DescriptorDetails:
        """Return the descriptor overview: entry terms, qualifiers, and links.

        ``includes`` forwards the API's ``includes`` selector (for example
        ``"terms,seealso,qualifiers"``); without it the route answers all
        three lists.
        """
        params: dict[str, Any] = {"descriptor": _resource_param(descriptor)}
        if includes is not None:
            params["includes"] = includes
        response = await self._client.request("GET", "lookup/details", params=params)
        body = self._client._parse_body(response)
        return validate_model(
            DescriptorDetails,
            body,
            request=attached_request(response),
            response=response,
        )

    async def years(self) -> list[str]:
        """Return the MeSH years the API can query, ``current`` first."""
        response = await self._client.request("GET", "lookup/years")
        body = self._client._parse_body(response)
        if not isinstance(body, list):
            raise APIError(
                f"The MeSH years route answered {body.__class__.__name__} "
                "where a JSON array was expected.",
                request=attached_request(response),
                response=response,
            )
        return [str(entry) for entry in body]

    async def labels(self, resource: str) -> list[str]:
        """Return the labels of one resource URI.

        ``resource`` accepts the bare id (``"D000001"``) or the full URI.
        The route answers label strings, not hit objects.
        """
        response = await self._client.request(
            "GET", "lookup/label", params={"resource": _resource_param(resource)}
        )
        body = self._client._parse_body(response)
        if not isinstance(body, list):
            raise APIError(
                f"The MeSH label route answered {body.__class__.__name__} "
                "where a JSON array was expected.",
                request=attached_request(response),
                response=response,
            )
        return [str(entry) for entry in body]

    async def _list(self, route: str, params: dict[str, Any]) -> list[LookupHit]:
        """Fetch one lookup route and validate its hit array."""
        response = await self._client.request("GET", f"lookup/{route}", params=params)
        body = self._client._parse_body(response)
        if not isinstance(body, list):
            raise APIError(
                f"The MeSH lookup route answered {body.__class__.__name__} "
                "where a JSON array was expected.",
                request=attached_request(response),
                response=response,
            )
        return [
            validate_model(
                LookupHit, hit, request=attached_request(response), response=response
            )
            for hit in body
        ]


__all__ = ["MATCH_MODES", "LookupResource"]
