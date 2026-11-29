"""Client for the OpenAlex publishers endpoint."""

from ..models import Publisher
from .dialect import OpenAlexResource


class PublishersResource(OpenAlexResource[Publisher]):
    """Client for the ``/publishers`` endpoint."""

    path = "publishers"
    model = Publisher
