"""Typed filter model for the lobid-gnd search route.

The API reads Elasticsearch query strings. A bogus ``filter`` value does
not raise an error upstream: it answers an empty result set, so the typed
model exists to catch typos on the client side.
"""

from pydantic import BaseModel

__all__ = ["GndFilter"]


class GndFilter(BaseModel):
    """Filters for ``client.authorities.search()``.

    ``entity_type`` becomes the ``filter=type:<value>`` parameter. The
    values the reconciliation manifest publishes are the entries of
    ``bibliofabric.lobidgnd.GND_ENTITY_TYPES``; upstream also indexes more
    specific types (for example ``MusicalCorporateBody``), which pass
    through unchanged.
    """

    entity_type: str
