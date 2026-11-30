"""Resource for the NIH RePORTER ``/v2/publications/search`` route."""

from bibliofabric import unsupported_operation

from ..dialect import NIHREPORTER_DIALECT
from ..models import Publication
from .resources import NihReporterResource


class PublicationsResource(NihReporterResource[Publication]):
    """Client for the ``/v2/publications/search`` route.

    ``batch_get()`` fetches by ``field="pmid"``, ``"appl_id"``, or
    ``"core_project_num"``, each mapped to its criteria key. Offset paging
    reaches at most record 9,999 of a query, and the route has no free-text
    criterion.
    """

    path = "publications/search"
    model = Publication
    dialect = NIHREPORTER_DIALECT
    _batch_criteria_keys = {
        "pmid": "pmids",
        "appl_id": "appl_ids",
        "core_project_num": "core_project_nums",
    }

    get = unsupported_operation("get")
    exists = unsupported_operation("exists")


__all__ = ["PublicationsResource"]
