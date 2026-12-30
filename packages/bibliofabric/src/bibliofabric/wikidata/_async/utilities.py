"""Client for the small Action API read modules.

These modules wrap ``wbavailablebadges``, ``wbformatentities``,
``wbformatvalue``, ``wbparsevalue``, ``wbsgetsuggestions`` (the property
suggester), and ``wbcheckconstraints``. Each method maps one module; the
parameter facts are recorded
in ``docs/wikidata/upstream-quirks.md``. An HTTP 200 ``{"error": ...}``
body raises through the unwrapper instead of reading as an empty answer,
and the multi-id parameters chunk at the Action API's 50-value limit.
"""

import json
from collections.abc import Sequence
from typing import Any, cast

from bibliofabric import BaseApiClient, attached_request, validate_model
from bibliofabric.concurrency import run_chunks
from bibliofabric.exceptions import ConfigurationError

from ..dialect import ACTION_PATH, MAX_IDS_PER_REQUEST
from ..ids import normalize_wikidata_id
from ..models import (
    CheckedClaim,
    ConstraintChecksByProperty,
    ParsedValue,
    PropertySuggestion,
)
from ..unwrapper import WikidataUnwrapper


class UtilitiesResource:
    """Client for the Action API utility read modules."""

    def __init__(self, client: BaseApiClient) -> None:
        """Build the resource client on a ``WikidataClient``."""
        self._client = client

    async def _module(self, action: str, params: dict[str, Any]) -> tuple[Any, Any]:
        """Send one Action API module request and parse its JSON body.

        MediaWiki answers soft and hard errors with HTTP 200 and an
        ``{"error": {...}}`` body; the unwrapper raises on that shape
        instead of returning an empty-looking payload.
        """
        response = await self._client.request(
            "GET",
            ACTION_PATH,
            params={"action": action, "format": "json", **params},
        )
        body = self._client._parse_body(response)
        cast(WikidataUnwrapper, self._client._unwrapper)._raise_errors(
            body, request=attached_request(response), response=response
        )
        return body, response

    async def available_badges(self) -> list[str]:
        """Return every badge id usable on site links (``wbavailablebadges``)."""
        body, _response = await self._module("wbavailablebadges", {})
        badges = body.get("badges") if isinstance(body, dict) else None
        return [str(badge) for badge in badges or []]

    async def format_entities(
        self,
        ids: Sequence[str],
        *,
        concurrency: int | None = None,
    ) -> dict[str, str]:
        """Return HTML links per id (``wbformatentities``).

        Ids are normalized and sent in chunks of 50, the Action API's
        multi-value limit. ``concurrency`` caps the chunks in flight for this
        call; ``None`` uses the client's configured ``max_concurrency``. The
        module ignores ``props`` and ``languages`` with a warning, so they are
        not offered here.
        """
        if not ids:
            raise ConfigurationError("format_entities requires at least one id.")
        normalized = [normalize_wikidata_id(entity_id) for entity_id in ids]
        chunks = [
            normalized[start : start + MAX_IDS_PER_REQUEST]
            for start in range(0, len(normalized), MAX_IDS_PER_REQUEST)
        ]

        async def fetch_chunk(chunk: list[str]) -> dict[str, str]:
            body, _response = await self._module(
                "wbformatentities", {"ids": "|".join(chunk)}
            )
            table = body.get("wbformatentities") if isinstance(body, dict) else None
            return {str(key): str(value) for key, value in (table or {}).items()}

        chunk_links = await run_chunks(
            fetch_chunk,
            chunks,
            concurrency=concurrency,
            default_concurrency=self._client.settings.max_concurrency,
        )
        links: dict[str, str] = {}
        for chunk_link in chunk_links:
            links.update(chunk_link)
        return links

    async def format_value(self, datavalue: dict[str, Any], datatype: str) -> str:
        """Return the HTML rendering of one datavalue (``wbformatvalue``).

        ``datavalue`` is the ``{"type": ..., "value": ...}`` shape; the
        service answers ``baddatavalue`` without the ``type`` key.
        """
        body, _response = await self._module(
            "wbformatvalue",
            {"datavalue": json.dumps(datavalue), "datatype": datatype},
        )
        return str(body.get("result")) if isinstance(body, dict) else ""

    async def parse_value(
        self,
        values: Sequence[str],
        *,
        datatype: str,
    ) -> list[ParsedValue]:
        """Parse serialized values against a datatype (``wbparsevalue``)."""
        if not values:
            raise ConfigurationError("parse_value requires at least one value.")
        body, response = await self._module(
            "wbparsevalue", {"values": "|".join(values), "datatype": datatype}
        )
        results = body.get("results") if isinstance(body, dict) else None
        return [
            validate_model(
                ParsedValue,
                item,
                request=attached_request(response),
                response=response,
            )
            for item in results or []
        ]

    async def suggestions(
        self,
        *,
        entity: str | None = None,
        property_ids: Sequence[str] | None = None,
        types: Sequence[str] | None = None,
        language: str | None = None,
        limit: int | None = None,
        continuation: str | None = None,
        concurrency: int | None = None,
    ) -> list[PropertySuggestion]:
        """Return property suggestions (``wbsgetsuggestions``).

        The module answers an error unless ``entity`` or ``property_ids``
        is given, so neither being set raises
        ``ConfigurationError`` before a request is sent. At most 50
        ``property_ids`` fit one request, so longer lists are sent in
        chunks and the suggestions concatenate in order. ``concurrency`` caps
        the chunks in flight for this call; ``None`` uses the client's
        configured ``max_concurrency``.
        """
        if entity is None and not property_ids:
            raise ConfigurationError(
                "suggestions requires entity= or property_ids=; the module "
                "answers propertysuggester-wbsgetsuggestions-either-entity-"
                "or-properties without both."
            )
        params: dict[str, Any] = {}
        if entity is not None:
            params["entity"] = normalize_wikidata_id(entity)
        if types:
            params["types"] = "|".join(types)
        if language is not None:
            params["language"] = language
        if limit is not None:
            params["limit"] = str(limit)
        if continuation is not None:
            params["continue"] = continuation
        property_chunks: list[list[str]]
        if property_ids:
            property_chunks = [
                list(property_ids[start : start + MAX_IDS_PER_REQUEST])
                for start in range(0, len(property_ids), MAX_IDS_PER_REQUEST)
            ]
        else:
            property_chunks = [[]]

        async def fetch_chunk(chunk: list[str]) -> list[PropertySuggestion]:
            request_params = dict(params)
            if chunk:
                request_params["properties"] = "|".join(chunk)
            body, response = await self._module("wbsgetsuggestions", request_params)
            search = body.get("search") if isinstance(body, dict) else None
            return [
                validate_model(
                    PropertySuggestion,
                    item,
                    request=attached_request(response),
                    response=response,
                )
                for item in search or []
            ]

        chunk_suggestions = await run_chunks(
            fetch_chunk,
            property_chunks,
            concurrency=concurrency,
            default_concurrency=self._client.settings.max_concurrency,
        )
        return [item for group in chunk_suggestions for item in group]

    async def check_constraints(
        self,
        ids: Sequence[str],
        *,
        claim_ids: Sequence[str] | None = None,
        constraint_ids: Sequence[str] | None = None,
        statuses: Sequence[str] | None = None,
        concurrency: int | None = None,
    ) -> dict[str, ConstraintChecksByProperty]:
        """Check constraint compliance of entities (``wbcheckconstraints``).

        The module's entity parameter is ``id``;
        ``entity`` or ``entityid`` answer the ``no-data`` error. Each
        result carries the claim id, the constraint, and the check status
        per claim. At most 50 ids fit one request, so longer lists are sent
        in chunks and the reports merge. ``concurrency`` caps the chunks in
        flight for this call; ``None`` uses the client's configured
        ``max_concurrency``.
        """
        if not ids:
            raise ConfigurationError("check_constraints requires at least one id.")
        normalized = [normalize_wikidata_id(entity_id) for entity_id in ids]
        extras: dict[str, Any] = {}
        if claim_ids:
            extras["claimid"] = "|".join(claim_ids)
        if constraint_ids:
            extras["constraintid"] = "|".join(constraint_ids)
        if statuses:
            extras["status"] = "|".join(statuses)
        chunks = [
            normalized[start : start + MAX_IDS_PER_REQUEST]
            for start in range(0, len(normalized), MAX_IDS_PER_REQUEST)
        ]

        async def fetch_chunk(
            chunk: list[str],
        ) -> dict[str, ConstraintChecksByProperty]:
            params: dict[str, Any] = {"id": "|".join(chunk), **extras}
            body, response = await self._module("wbcheckconstraints", params)
            table = body.get("wbcheckconstraints") if isinstance(body, dict) else None
            chunk_report: dict[str, ConstraintChecksByProperty] = {}
            for entity_id, entity_report in (table or {}).items():
                claims = (
                    entity_report.get("claims", {})
                    if isinstance(entity_report, dict)
                    else {}
                )
                chunk_report[str(entity_id)] = {
                    str(property_id): [
                        validate_model(
                            CheckedClaim,
                            item,
                            request=attached_request(response),
                            response=response,
                        )
                        for item in items
                    ]
                    for property_id, items in claims.items()
                }
            return chunk_report

        chunk_reports = await run_chunks(
            fetch_chunk,
            chunks,
            concurrency=concurrency,
            default_concurrency=self._client.settings.max_concurrency,
        )
        report: dict[str, ConstraintChecksByProperty] = {}
        for chunk_report in chunk_reports:
            report.update(chunk_report)
        return report


__all__ = ["UtilitiesResource"]
