"""Export adapter: OAPEN works as source-neutral export records.

Importing this module registers the :class:`OapenWork` adapter on
:func:`bibliofabric.export.record.as_record`; the package ``__init__`` does
that on import.
"""

from bibliofabric.dspace import work_to_record
from bibliofabric.export.record import ExportRecord, as_record

from .models import OapenWork


@as_record.register
def _(work: OapenWork) -> ExportRecord:
    """Map a OAPEN work to an :class:`ExportRecord` keyed by handle."""
    return work_to_record(work, source="oapen")
