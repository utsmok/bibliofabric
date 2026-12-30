"""Wikidata implementation of bibliofabric's ``ResponseUnwrapper`` protocol.

MediaWiki Action API errors come back as HTTP 200 with an ``error`` body.

Soft errors (an unknown parameter value, an unknown module, too many ids)
and hard errors alike answer with 200, so the unwrapper raises on that shape
instead of reporting an empty result. ``no-such-entity`` maps to
:class:`~bibliofabric.exceptions.NotFoundError`, transient overload and rate
limit codes (``ratelimited``, ``cirrussearch-too-busy-error``, ``maxlag``,
``readonly``) map to :class:`~bibliofabric.exceptions.RateLimitError`, and
every other error envelope raises :class:`~bibliofabric.exceptions.APIError`.
All of them carry the request and response when the caller passes them. The
unwrapper also reads ``search`` records, ``searchinfo`` metadata, and single
entities out of the envelopes.
"""

from typing import Any

import httpx

from bibliofabric.exceptions import APIError, NotFoundError, RateLimitError
from bibliofabric.unwrap import require_list

#: MediaWiki Action API error codes that signal transient overload or pacing.
TRANSIENT_ERROR_CODES: frozenset[str] = frozenset(
    {"ratelimited", "cirrussearch-too-busy-error", "maxlag", "readonly"}
)


def transient_error_code(body: Any) -> str | None:
    """Return the MediaWiki error code when ``body`` names a transient error."""
    error = body.get("error") if isinstance(body, dict) else None
    if not error:
        return None
    code = error.get("code") if isinstance(error, dict) else error
    if isinstance(code, str) and code in TRANSIENT_ERROR_CODES:
        return code
    return None


class WikidataUnwrapper:
    """Extracts results, totals, and metadata from Action API JSON."""

    def _raise_errors(
        self,
        body: Any,
        *,
        request: httpx.Request | None = None,
        response: httpx.Response | None = None,
    ) -> None:
        error = body.get("error") if isinstance(body, dict) else None
        if error:
            code = error.get("code", "unknown") if isinstance(error, dict) else error
            info = error.get("info", "") if isinstance(error, dict) else ""
            message = f"Wikidata API rejected the request: {code}: {info}"
            if code == "no-such-entity":
                raise NotFoundError(
                    message, body=error, request=request, response=response
                )
            if transient_error_code(body) is not None:
                raise RateLimitError(
                    message, body=error, request=request, response=response
                )
            raise APIError(message, body=error, request=request, response=response)

    def results(
        self,
        body: Any,
        *,
        request: httpx.Request | None = None,
        response: httpx.Response | None = None,
    ) -> list[dict[str, Any]]:
        """Return the ``search`` records of a ``wbsearchentities`` response.

        A ``wbsearchentities`` answer always carries ``search``, even when
        it is empty; a body with ``searchinfo`` but no ``search`` list is
        a malformed answer and raises :class:`APIError`. Bodies of the
        other Action API verbs (``entities``, ``claims``) carry no
        ``searchinfo``, read no results here, and return ``[]``.
        """
        self._raise_errors(body, request=request, response=response)
        if isinstance(body, dict) and "searchinfo" in body:
            return require_list(body, "Wikidata", "search")
        return []

    def item(
        self,
        body: Any,
        *,
        request: httpx.Request | None = None,
        response: httpx.Response | None = None,
    ) -> dict[str, Any]:
        """Return the single entity of a one-id ``wbgetentities`` response.

        An unknown lexeme or property id answers with a ``missing`` stub
        instead of an error, which raises ``NotFoundError`` here.
        """
        self._raise_errors(body, request=request, response=response)
        entities = body.get("entities") if isinstance(body, dict) else None
        if isinstance(entities, dict) and len(entities) == 1:
            record = next(iter(entities.values()))
            if isinstance(record, dict):
                if is_missing(record):
                    raise not_found_error(
                        str(record.get("id", "")), request=request, response=response
                    )
                return record
        return {}

    def total(
        self,
        body: Any,
        *,
        request: httpx.Request | None = None,
        response: httpx.Response | None = None,
    ) -> int | None:
        """Return ``None``; ``wbsearchentities`` reports no total."""
        self._raise_errors(body, request=request, response=response)
        return None

    def next_cursor(
        self,
        body: Any,
        *,
        request: httpx.Request | None = None,
        response: httpx.Response | None = None,
    ) -> str | None:
        """Return ``None``; search pages by ``continue`` offset, not cursor."""
        self._raise_errors(body, request=request, response=response)
        return None

    def meta(
        self,
        body: Any,
        *,
        request: httpx.Request | None = None,
        response: httpx.Response | None = None,
    ) -> dict[str, Any]:
        """Return the envelope minus ``search`` (``searchinfo``, ``success``)."""
        self._raise_errors(body, request=request, response=response)
        if not isinstance(body, dict):
            return {}
        return {key: value for key, value in body.items() if key != "search"}


def is_missing(record: dict[str, Any]) -> bool:
    """Return whether a ``wbgetentities`` record is a ``missing`` stub."""
    return "missing" in record


def rejected_id(body: Any) -> str | None:
    """Return the id that a ``no-such-entity`` error names, if any.

    An unknown item, form, or sense id fails the whole request, and the
    error body carries that id as ``id``.
    """
    error = body.get("error") if isinstance(body, dict) else None
    if isinstance(error, dict) and error.get("code") == "no-such-entity":
        entity_id = error.get("id")
        if isinstance(entity_id, str):
            return entity_id
    return None


def not_found_error(
    entity_id: str,
    *,
    request: httpx.Request | None = None,
    response: httpx.Response | None = None,
) -> NotFoundError:
    """Build the ``NotFoundError`` for an entity that the API does not know."""
    return NotFoundError(
        "Wikidata API rejected the request: no-such-entity: "
        f'Could not find an entity with the ID "{entity_id}".',
        request=request,
        response=response,
    )


__all__ = [
    "TRANSIENT_ERROR_CODES",
    "WikidataUnwrapper",
    "is_missing",
    "not_found_error",
    "rejected_id",
    "transient_error_code",
]
