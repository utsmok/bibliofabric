"""Client for the OpenAlex topics endpoint."""

from ..models import Topic
from .dialect import OpenAlexResource


class TopicsResource(OpenAlexResource[Topic]):
    """Client for the ``/topics`` endpoint."""

    path = "topics"
    model = Topic
