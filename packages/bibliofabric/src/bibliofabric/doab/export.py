"""Export adapter: DOAB works as source-neutral export records.

Importing this module registers the :class:`DoabWork` adapter on
:func:`bibliofabric.export.record.as_record`; the package ``__init__`` does
that on import.
"""

from bibliofabric.dspace import work_to_record
from bibliofabric.export.record import ExportRecord, as_record

from .models import DoabWork


@as_record.register
def _(work: DoabWork) -> ExportRecord:
    """Map a DOAB work to an :class:`ExportRecord` keyed by handle."""
    return work_to_record(work, source="doab")
