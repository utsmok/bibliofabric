"""Pydantic filter models for the Mir@bel list routes.

Every declared field maps to one query parameter of the route it belongs
to. Extra fields pass through as further query parameters, so route
parameters without a declared field stay reachable. List values join with
commas (the API accepts at most 200 identifiers per list), and ``None``
fields drop out. Booleans travel as ``1``/``0`` because the API rejects
``true``/``false`` with HTTP 400; the dialect's ``bool_param_style``
drives that conversion, so no client-side hook is needed.

The text filter ``titre`` ignores the leading article, ``"Monde%"`` anchors
the match at the start, and ``"Monde"`` (no wildcard) matches anywhere. At
least one criterion must be set on the two access routes; the client
raises ``ConfigurationError`` before sending a request otherwise.
"""

from pydantic import BaseModel, ConfigDict

from bibliofabric.filters import IdFilter, StrFilter

_SharedConfig = ConfigDict(extra="allow")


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
]
