"""Resource for the NIH RePORTER ``/v2/projects/search`` route."""

from bibliofabric import unsupported_operation

from ..dialect import PROJECTS_DIALECT
from ..models import Project
from .resources import NihReporterResource


class ProjectsResource(NihReporterResource[Project]):
    """Client for the ``/v2/projects/search`` route.

    ``get()`` and ``exists()`` raise :class:`ConfigurationError`: the API
    has no single-record route. ``batch_get()`` fetches many application
    ids through the ``appl_ids`` criterion; one query serves at most 500
    records, and offset paging reaches at most record 14,999 of a query.
    """

    path = "projects/search"
    model = Project
    dialect = PROJECTS_DIALECT
    _batch_criteria_keys = {"appl_id": "appl_ids"}

    get = unsupported_operation("get")
    exists = unsupported_operation("exists")


__all__ = ["ProjectsResource"]
