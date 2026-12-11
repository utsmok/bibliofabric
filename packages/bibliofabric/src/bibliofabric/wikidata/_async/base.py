"""Base shared by the Wikidata resources."""

from typing import Any, override

from pydantic import BaseModel

from bibliofabric import Resource

from ..dialect import WIKIDATA_DIALECT
from ..ids import normalize_wikidata_id


class WikidataResource[E: BaseModel](Resource[E]):
    """Base client for Action API resources: dialect and id normalization."""

    path = "w/api.php"
    dialect = WIKIDATA_DIALECT

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the bare canonical id (``Q42``, ``P31``, ``L1``)."""
        return normalize_wikidata_id(value)


def join_values(values: Any) -> Any:
    """Join a sequence for MediaWiki multi-value parameters (``|``).

    Scalars pass through as strings so an ``int`` or ``float`` parameter
    value serializes instead of raising. A ``bool`` maps to the Action API
    two-value spelling, ``yes`` and ``no`` (the API rejects the Python
    ``True`` and ``False`` spellings).
    """
    if values is None:
        return None
    if isinstance(values, bool):
        return "yes" if values else "no"
    if isinstance(values, str):
        return values
    if isinstance(values, int | float):
        return str(values)
    return "|".join(values)


__all__ = ["WikidataResource", "join_values"]
