"""Client for the OpenAlex sources endpoint."""

from ..models import Source
from .dialect import OpenAlexResource


class SourcesResource(OpenAlexResource[Source]):
    """Client for the ``/sources`` endpoint."""

    path = "sources"
    model = Source
