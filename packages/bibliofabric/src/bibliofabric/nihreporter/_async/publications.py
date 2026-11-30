"""Resource for the NIH RePORTER ``/v2/publications/search`` route."""

from bibliofabric import unsupported_operation

from ..dialect import NIHREPORTER_DIALECT
from ..models import Publication
from .resources import NihReporterResource


class PublicationsResource(NihReporterResource[Publication]):
    """Client for the ``/v2/publications/search`` route.

    ``batch_get()`` fetches by ``field="pmid"`` or ``"core_project_num"``,
    each mapped to its criteria key. Both criteria match several records per
    id (one publication appears once per linked project), and the route
    sorts by ``coreproject desc``, so a chunk of several ids misses records
    outside the first page; the resource therefore batches one id per
    request and returns one record per id. Offset paging reaches at most
    record 9,999 of a query, and the route has no free-text criterion.
    ``batch_get(field="appl_id")`` is not offered: the ``appl_ids`` criterion
    matches the publications of the application's whole project family, not
    the application itself, so a batch lookup for one application id cannot
    find its records reliably (see ``docs/nihreporter/upstream-quirks.md``).
    """

    path = "publications/search"
    model = Publication
    dialect = NIHREPORTER_DIALECT
    batch_size = 1
    _batch_criteria_keys = {
        "pmid": "pmids",
        "core_project_num": "core_project_nums",
    }

    get = unsupported_operation("get")
    exists = unsupported_operation("exists")


__all__ = ["PublicationsResource"]
