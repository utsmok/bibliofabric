"""Client for the OpenAlex institutions endpoint."""

from ..models import Institution
from .dialect import OpenAlexResource


class InstitutionsResource(OpenAlexResource[Institution]):
    """Client for the ``/institutions`` endpoint."""

    path = "institutions"
    model = Institution
