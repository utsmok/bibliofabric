"""Licenses resource: the ``/licenses`` list route.

Crossref has no single-license route (verified live: ``/licenses/{id}``
returns 404); only the list endpoint exists.
"""

from bibliofabric import unsupported_operation

from ..models import License
from .dialect import CrossrefResource


class LicensesResource(CrossrefResource[License]):
    """Typed client for the Crossref ``/licenses`` route (list/iterate only)."""

    path = "licenses"
    model = License

    get = unsupported_operation("get", use="search() or iterate()")
    exists = unsupported_operation("exists", use="search() or iterate()")
    batch_get = unsupported_operation("batch_get", use="search() or iterate()")
