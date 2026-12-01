"""Resource for ``esearch.fcgi``: the uid search of the E-utilities."""

from bibliofabric import Resource, unsupported_operation

from ..config import common_params, pubmed_settings_of
from ..dialect import PUBMED_ESEARCH_DIALECT
from ..models import Uid


class IdsResource(Resource[Uid]):
    """Search PubMed uids through ``esearch.fcgi``.

    ``query`` is a PubMed search term, for example ``CRISPR review`` or
    ``aspirin[ti] AND 2023[dp]``. The route pages by the ``retstart`` offset
    with ``retmax`` records per page. Every result is one uid. ``search()``
    accepts ``params=`` with any other wire parameter, for example
    ``params={"usehistory": "y"}`` (the answer's ``Page.meta`` then carries
    ``webenv`` and ``querykey`` for follow-up esummary/efetch calls),
    ``sort``, ``datetype``, ``mindate``, and ``maxdate``. ``count()`` asks
    for ``retmax=0``, which the API answers with the hit count only.
    """

    path = "esearch.fcgi"
    model = Uid
    dialect = PUBMED_ESEARCH_DIALECT
    batch_size = 0

    get = unsupported_operation(
        "get",
        use="client.summaries.get() or client.records.get() for one record",
    )
    exists = unsupported_operation(
        "exists",
        use="client.summaries.get() or client.records.get() to check one uid",
    )

    def _default_params(self) -> dict[str, str]:
        """Parameters sent with every esearch request."""
        settings = pubmed_settings_of(self._client)
        return {"db": "pubmed", "retmode": "json", **common_params(settings)}


__all__ = ["IdsResource"]
