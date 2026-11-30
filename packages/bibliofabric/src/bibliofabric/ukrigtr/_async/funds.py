"""Client for fund search and fund records."""

from ..models.records import Fund
from .resources import UKRIGTR_DIALECT, UkriGtrResource


class FundsResource(UkriGtrResource[Fund]):
    """Client for fund records: ``/funds`` queries and ``/funds/{id}``.

    The fund records of one project or organisation live on the
    ``projects.funds()`` and ``organisations.funds()`` methods.
    """

    path = "funds"
    model = Fund
    dialect = UKRIGTR_DIALECT


__all__ = ["FundsResource"]
