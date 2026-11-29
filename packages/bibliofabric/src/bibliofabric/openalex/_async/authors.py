"""Client for the OpenAlex authors endpoint."""

from ..models import Author
from .dialect import OpenAlexResource


class AuthorsResource(OpenAlexResource[Author]):
    """Client for the ``/authors`` endpoint."""

    path = "authors"
    model = Author
