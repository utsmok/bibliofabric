"""Prefixes resource: ``/prefixes/{prefix}`` and its works scope.

Crossref serves no ``/prefixes`` list route (verified live: 404); prefixes
are only addressable individually.
"""

from urllib.parse import quote

from bibliofabric import unsupported_operation

from ..models import Prefix
from .dialect import CrossrefResource
from .works import WorksResource, scoped_works


class PrefixesResource(CrossrefResource[Prefix]):
    """Typed client for the Crossref ``/prefixes/{prefix}`` route."""

    path = "prefixes"
    model = Prefix

    def works(self, prefix: str | int) -> WorksResource:
        """Return a works resource bound to ``prefixes/{prefix}/works``.

        Repeated calls with the same prefix return the same object.
        """
        prefix = quote(str(prefix).strip(), safe="")
        return scoped_works(
            self,
            f"prefixes/{prefix}/works",
            lambda: WorksResource(self._client, path=f"prefixes/{prefix}/works"),
        )

    search = unsupported_operation("search", use="get(prefix) or works(prefix)")
    batch_get = unsupported_operation("batch_get", use="get(prefix) or works(prefix)")
    count = unsupported_operation("count", use="get(prefix) or works(prefix)")
    iterate = unsupported_operation("iterate", use="get(prefix) or works(prefix)")
