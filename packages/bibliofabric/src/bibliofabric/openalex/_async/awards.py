"""Client for the OpenAlex awards endpoint."""

from ..models import Award
from .dialect import OpenAlexResource


class AwardsResource(OpenAlexResource[Award]):
    """Client for the ``/awards`` endpoint."""

    path = "awards"
    model = Award
