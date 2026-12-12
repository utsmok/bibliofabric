"""Envelope unwrappers for the Gateway to Research API.

Every bulk route answers one envelope: ``page``, ``size``, ``totalPages``,
``totalSize``, ``links``, ``ext``, plus one list per collection. Single-entity
routes answer the record itself, with no wrapper key. The outcomes routes
replace the single collection key with one list per outcome type
(``publication``, ``keyFinding``, ...), which the outcomes unwrapper merges.

This module does no I/O, so it lives outside ``_async/`` and has no sync twin;
both client variants import the same classes.
"""

from typing import Any

from bibliofabric.exceptions import APIError
from bibliofabric.unwrap import require_any_list

#: The collection key of each bulk envelope, and the key order the merged
#: outcomes stream groups by (upstream orders the stream alphabetically by
#: type name).
COLLECTION_KEYS = ("fund", "organisation", "person", "project")

OUTCOME_TYPE_KEYS = (
    "artisticAndCreativeProduct",
    "collaboration",
    "dissemination",
    "exploitation",
    "furtherFunding",
    "futherfunding",
    # The per-type /outcomes/furtherfundings route spells its envelope key
    # "futherfunding" (one "r"); the merged stream spells it "furtherFunding".
    "impactSummary",
    "intellectualProperty",
    "keyFinding",
    "otherResearchItem",
    "policyInfluence",
    "product",
    "publication",
    "researchDatabaseAndModel",
    "researchMaterial",
    "softwareAndTechnicalProduct",
    "spinOut",
)


def _int_or_none(value: Any) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return None


class GtrUnwrapper:
    """Extracts records, totals, and metadata from GTR envelopes.

    ``results()`` reads the single collection key the route carries
    (``project``, ``person``, ``organisation``, or ``fund``); ``item()``
    returns the body of a single-entity route unchanged.
    """

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the records of the collection key the body carries, in order.

        A GtR list answer always carries its collection key, even when it
        is empty; a body with none of the collection keys is a malformed
        answer and raises :class:`APIError` instead of reading as an empty
        page.
        """
        return require_any_list(
            body, "Gateway to Research", *[(key,) for key in COLLECTION_KEYS]
        )

    def item(self, body: Any) -> dict[str, Any]:
        """Return the record of a single-entity route (no wrapper key)."""
        return body if isinstance(body, dict) else {}

    def total(self, body: Any) -> int | None:
        """Return ``totalSize``, or ``None`` when absent."""
        return _int_or_none(body.get("totalSize")) if isinstance(body, dict) else None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; the API pages by page number, not by cursor."""
        if not isinstance(body, dict):
            return None
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus the collection keys."""
        if not isinstance(body, dict):
            return {}
        return {key: value for key, value in body.items() if key not in COLLECTION_KEYS}


class GtrOutcomesUnwrapper:
    """Extracts merged records from the multi-type outcomes envelopes.

    The ``/outcomes`` routes answer one list per outcome type instead of a
    single collection key; ``results()`` concatenates the lists in the
    upstream type order. Single-entity routes (``/outcomes/{type}/{id}``)
    answer the record itself.
    """

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the records of every outcome type list, in upstream order.

        An outcomes answer carries one list per outcome type present; the
        lists concatenate in the upstream type order. A body with none of
        the outcome type lists is a malformed answer and raises
        :class:`APIError` instead of reading as an empty page.
        """
        if not isinstance(body, dict):
            raise APIError(
                f"Expected a GtR outcomes object body, got {type(body).__name__}."
            )
        records: list[Any] = []
        for key in OUTCOME_TYPE_KEYS:
            entries = body.get(key)
            if isinstance(entries, list):
                records.extend(entries)
        if not records and not any(key in body for key in OUTCOME_TYPE_KEYS):
            raise APIError(
                "Expected a GtR outcomes answer with an outcome type list, "
                f"got an object with keys {sorted(body)}."
            )
        return records

    def item(self, body: Any) -> dict[str, Any]:
        """Return the record of a single-entity route (no wrapper key)."""
        return body if isinstance(body, dict) else {}

    def total(self, body: Any) -> int | None:
        """Return ``totalSize`` (all outcome types combined)."""
        return _int_or_none(body.get("totalSize")) if isinstance(body, dict) else None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; the API pages by page number, not by cursor."""
        if not isinstance(body, dict):
            return None
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus the outcome type lists."""
        if not isinstance(body, dict):
            return {}
        return {
            key: value for key, value in body.items() if key not in OUTCOME_TYPE_KEYS
        }


__all__ = [
    "COLLECTION_KEYS",
    "OUTCOME_TYPE_KEYS",
    "GtrOutcomesUnwrapper",
    "GtrUnwrapper",
]
