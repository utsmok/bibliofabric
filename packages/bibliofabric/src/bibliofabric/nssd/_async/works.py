"""Client for the NSSD literature search route."""

from bibliofabric import unsupported_operation

from ..dialect import NSSD_SEARCH_PATH
from ..models import NssdArticle
from .resources import NssdResource


class WorksResource(NssdResource[NssdArticle]):
    """Client for the ``searchHandler/search`` route: literature records.

    The route answers one page of records for a Boolean query.
    :meth:`search` and :meth:`first` run it; :meth:`count` reads the
    ``total`` of a one-row page. NSSD has no record-by-id route, so
    :meth:`get` and :meth:`exists` refuse to run; open
    :attr:`NssdArticle.url` in a browser instead.
    """

    path = NSSD_SEARCH_PATH
    model = NssdArticle
    batch_size = 0

    get = unsupported_operation(
        "get",
        use="search() with a field-coded expression; NSSD has no JSON "
        "record route, so open the record url in a browser instead",
    )
    exists = unsupported_operation("exists", use="search() with a query")


__all__ = ["WorksResource"]
