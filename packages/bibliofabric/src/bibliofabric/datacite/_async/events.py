"""Client for the DataCite ``/events`` endpoint."""

from ..dialect import DATACITE_EVENT_SORT_OPTIONS, dialect_with
from ..models import DataCiteEvent
from .resources import DataCiteResource


class EventsResource(DataCiteResource[DataCiteEvent]):
    """Client for the ``/events`` endpoint.

    Events are the citation graph DataCite records between identifiers;
    the collection is large, so prefer ``first()``, ``search()`` with a
    filter, or ``count()`` over full ``iterate()`` walks.
    """

    path = "events"
    model = DataCiteEvent
    dialect = dialect_with("fields[events]")
    _sort_options = DATACITE_EVENT_SORT_OPTIONS


__all__ = ["EventsResource"]
