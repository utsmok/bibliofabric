"""Pydantic filter models for the Mir@bel list routes.

Every field maps to one query parameter of the route it belongs to. List
values join with commas (the API accepts at most 200 identifiers per list),
booleans travel as ``1``/``0`` (the API rejects ``true``/``false`` with
HTTP 400), and ``None`` fields drop out.

The text filter ``titre`` ignores the leading article, ``"Monde%"`` anchors
the match at the start, and ``"Monde"`` (no wildcard) matches anywhere. At
least one criterion must be set on the two access routes; the client
raises ``ConfigurationError`` before sending a request otherwise.
"""

from collections.abc import Mapping
from typing import Any

from pydantic import BaseModel, ConfigDict

from bibliofabric.filters import IdFilter, StrFilter, serialize_filter_params

_SharedConfig = ConfigDict(extra="forbid")


def serialize_01_params(
    filters: BaseModel | Mapping[str, Any] | None,
) -> dict[str, str]:
    """Serialize filters the way Mir@bel reads booleans.

    The core serializer formats booleans as ``true``/``false``, but Mir@bel
    rejects those spellings with HTTP 400 ("Arguments non-valides") and
    expects ``1``/``0``.
    """
    if filters is None:
        return {}
    raw = (
        filters.model_dump(mode="python", exclude_none=True, by_alias=True)
        if isinstance(filters, BaseModel)
        else {k: v for k, v in filters.items() if v is not None}
    )
    bool_keys = {k for k, v in raw.items() if isinstance(v, bool)}
    serialized = serialize_filter_params(filters)
    return {
        key: ({"true": "1", "false": "0"}[value] if key in bool_keys else value)
        for key, value in serialized.items()
    }


class TitreFilters(BaseModel):
    """Filters of ``GET /titres``. Mir@bel combines them with a logical AND."""

    model_config = _SharedConfig

    actif: bool | None = None
    """Only active titles, excluding replaced ones."""
    grappeid: int | None = None
    """Numeric id of a grappe (title bundle); private grappes need a key."""
    id: IdFilter = None
    """Mir@bel title id, or a comma-joined list of at most 200."""
    issn: StrFilter = None
    """ISSN (or ISSN-e, ISSN-l) of the form ``XXXX-XXXX``; the hyphen and
    the check digit are optional. One value or a comma-joined list."""
    revueid: IdFilter = None
    """Mir@bel journal id, or a comma-joined list of at most 200."""
    sudoc: StrFilter = None
    """SUDOC PPN identifier."""
    themeid: int | None = None
    """Numeric id of a theme from the ``/themes`` tree."""
    titre: str | None = None
    """Title text; see the module docstring for the matching rules."""
    worldcat: IdFilter = None
    """Worldcat OCN, or a comma-joined list of at most 200."""


class AccesRevueFilters(BaseModel):
    """Filters of ``GET /acces/revue``. At least one criterion is required."""

    model_config = _SharedConfig

    issn: StrFilter = None
    """ISSN of the form ``XXXX-XXXX``; one value or a comma-joined list."""
    revueid: IdFilter = None
    """Mir@bel journal id, or a comma-joined list of at most 200."""
    sudoc: StrFilter = None
    """SUDOC PPN identifier."""
    worldcat: IdFilter = None
    """Worldcat id, or a comma-joined list."""


class AccesTitreFilters(BaseModel):
    """Filters of ``GET /acces/titres``. At least one criterion is required."""

    model_config = _SharedConfig

    actif: bool | None = None
    """Only active titles, excluding replaced ones."""
    id: IdFilter = None
    """Mir@bel title id, or a comma-joined list of at most 200."""
    issn: StrFilter = None
    """ISSN (or ISSN-e, ISSN-l); one value or a comma-joined list."""
    revueid: IdFilter = None
    """Mir@bel journal id, or a comma-joined list of at most 200."""
    sudoc: StrFilter = None
    """SUDOC PPN identifier."""
    titre: str | None = None
    """Title text; see the module docstring for the matching rules."""
    worldcat: IdFilter = None
    """Worldcat OCN, or a comma-joined list of at most 200."""
    possession: bool | None = None
    """Restrict to the titles the partner owns; needs a partner key."""
    abonnement: bool | None = None
    """Restrict to the titles the partner subscribes to; needs a key."""


__all__ = [
    "AccesRevueFilters",
    "AccesTitreFilters",
    "TitreFilters",
    "serialize_01_params",
]
