"""Client for the registry location routes."""

from ..dialect import REGISTRY_API_BASE_URL
from ..models import Location
from .base import IdorgResource


class LocationsResource(IdorgResource[Location]):
    """Client for the ``/restApi/locations`` routes.

    A location is a country, and its id is the ISO 3166 country code, so
    ``get("GB")`` returns Great Britain and ``search()`` lists every
    location. The upstream ``findByCountryCode`` search route answers the
    same record as ``get()``, so the client wraps only the direct route.
    """

    path = f"{REGISTRY_API_BASE_URL}/restApi/locations"
    model = Location


__all__ = ["LocationsResource"]
