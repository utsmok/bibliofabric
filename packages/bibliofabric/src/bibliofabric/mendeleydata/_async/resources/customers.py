"""Client for the customer route of the Mendeley Data public API."""

from bibliofabric import unsupported_operation

from ...models import MendeleyDataCustomer
from .base import MendeleyDataResource


class CustomersResource(MendeleyDataResource[MendeleyDataCustomer]):
    """Client for ``GET /customers/{id}``.

    ``customer_id`` of a dataset record names the tenant that owns it, for
    example the public ``Mendeley Guests`` repository. The generic list
    operations raise: there is one route, for one customer.
    """

    path = "customers"
    model = MendeleyDataCustomer
    batch_size = 0

    search = unsupported_operation("search")
    iterate = unsupported_operation("iterate")
    collect = unsupported_operation("collect")
    first = unsupported_operation("first")
    count = unsupported_operation("count")


__all__ = ["CustomersResource"]
