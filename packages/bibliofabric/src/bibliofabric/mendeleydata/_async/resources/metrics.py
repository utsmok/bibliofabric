"""Client for the dataset metrics route of the Mendeley Data public API."""

from typing import override

from bibliofabric import unsupported_operation

from ...ids import normalize_dataset_id
from ...models import MendeleyDataMetrics
from .base import MendeleyDataResource


class MetricsResource(MendeleyDataResource[MendeleyDataMetrics]):
    """Client for ``GET /dataset_metrics/datasets/{id}``.

    ``get`` takes a dataset id like :meth:`DatasetsResource.get
    <bibliofabric.mendeleydata.DatasetsResource.get>`; the counts cover every
    version of the dataset. The generic list operations raise: there is one
    route, for one dataset.
    """

    path = "dataset_metrics/datasets"
    model = MendeleyDataMetrics
    batch_size = 0

    search = unsupported_operation("search")
    iterate = unsupported_operation("iterate")
    collect = unsupported_operation("collect")
    first = unsupported_operation("first")
    count = unsupported_operation("count")

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the bare lowercase dataset id (a dataset page URL also parses)."""
        return normalize_dataset_id(value)


__all__ = ["MetricsResource"]
