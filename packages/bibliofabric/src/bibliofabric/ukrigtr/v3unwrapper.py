"""Envelope unwrappers for the GTR-3 API (`https://gtr.ukri.org/api/v3`).

Every bulk route answers one envelope: ``paging`` (``page``, ``size``,
``totalPages``, ``totalSize``), ``totals``, ``facets``, ``common``, plus one
list per entity (``awardList``, ``personList``, ``organisationList``,
``outcomeList``). Single-entity routes answer an envelope that carries the
record under a ``*ListItem`` key next to detail-only blocks; the unwrapper
merges those into one record dict.

This module does no I/O, so it lives outside ``_async/`` and has no sync
twin; both client variants import the same classes.
"""

from typing import Any

from bibliofabric.exceptions import APIError
from bibliofabric.unwrap import require_any_list

#: The collection key of each bulk envelope.
V3_COLLECTION_KEYS = ("awardList", "personList", "organisationList", "outcomeList")

#: The key under which each single-entity route carries its record.
_V3_ITEM_KEYS = (
    "awardListItem",
    "personListItem",
    "organisationListItem",
    "outcomeListItem",
)


def _int_or_none(value: Any) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return None


class GtrV3Unwrapper:
    """Extracts records, totals, and metadata from GTR-3 envelopes.

    ``results()`` reads the entity list the body carries; award list entries
    wrap their record under ``awardListItem`` next to an optional
    ``entityLink``, so the record dict merges both. A page number beyond the
    envelope's ``totalPages`` reads as an empty page: upstream answers such
    pages with arbitrary windows instead of an error, and no record from
    those windows is trustworthy.
    """

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the records of the entity list the body carries, in order.

        A GtR-3 list answer always carries one entity list, even when it
        is empty; a body with none of the entity lists (after the
        beyond-the-end page check) is a malformed answer and raises
        :class:`APIError` instead of reading as an empty page.
        """
        if not isinstance(body, dict):
            raise APIError(f"Expected a GtR-3 object body, got {type(body).__name__}.")
        paging = body.get("paging")
        if isinstance(paging, dict):
            page = _int_or_none(paging.get("page"))
            total_pages = _int_or_none(paging.get("totalPages"))
            if page is not None and total_pages is not None and page > total_pages:
                return []
        entries = require_any_list(
            body, "Gateway to Research v3", *[(key,) for key in V3_COLLECTION_KEYS]
        )
        return [
            self._entry_record(entry) if isinstance(entry, dict) else entry
            for entry in entries
        ]

    def _entry_record(self, entry: dict[str, Any]) -> dict[str, Any]:
        """Merge one award list entry with its wrapped record, or pass through."""
        inner = entry.get("awardListItem")
        if not isinstance(inner, dict):
            return entry
        return {
            **inner,
            **{key: value for key, value in entry.items() if key != "awardListItem"},
        }

    def item(self, body: Any) -> dict[str, Any]:
        """Return the merged record of a single-entity route.

        The record under the ``*ListItem`` key merges with every sibling
        detail block except ``common``, which only carries the dataset
        refresh date. The outcome detail route nests its record inside
        ``outcomeDetails`` next to the award and abstract texts.
        """
        if not isinstance(body, dict):
            return {}
        for key in _V3_ITEM_KEYS:
            inner = body.get(key)
            if isinstance(inner, dict):
                return {
                    **inner,
                    **{
                        name: value
                        for name, value in body.items()
                        if name not in _V3_ITEM_KEYS and name != "common"
                    },
                }
        details = body.get("outcomeDetails")
        if isinstance(details, dict):
            inner = details.get("outcomeListItem")
            if isinstance(inner, dict):
                merged = {
                    **inner,
                    **{
                        name: value
                        for name, value in details.items()
                        if name not in {"outcomeListItem", "common"}
                    },
                }
                for name in ("award", "awardAbstractText"):
                    if name in body:
                        merged[name] = body[name]
                return merged
        return body

    def total(self, body: Any) -> int | None:
        """Return ``paging.totalSize``, or ``None`` when absent."""
        if not isinstance(body, dict):
            return None
        paging = body.get("paging")
        return (
            _int_or_none(paging.get("totalSize")) if isinstance(paging, dict) else None
        )

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; the API pages by page number, not by cursor."""
        if not isinstance(body, dict):
            return None
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus the entity lists."""
        if not isinstance(body, dict):
            return {}
        return {
            key: value for key, value in body.items() if key not in V3_COLLECTION_KEYS
        }


__all__ = ["V3_COLLECTION_KEYS", "GtrV3Unwrapper"]
