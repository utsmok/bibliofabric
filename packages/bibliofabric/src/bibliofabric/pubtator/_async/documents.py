"""Resource for the ``/search/`` route: publication search of PubTator 3."""

from bibliofabric import Resource, unsupported_operation

from ..dialect import PUBTATOR_SEARCH_DIALECT
from ..models import SearchDocument


class DocumentsResource(Resource[SearchDocument]):
    """Search annotated publications through ``/search/``.

    ``query`` is free text, an entity key answered by
    :meth:`PubtatorClient.entities.autocomplete` (``@CHEMICAL_remdesivir``),
    a boolean combination of entity keys, or a relation query
    (``relations:ANY|@CHEMICAL_Doxorubicin|DISEASE``). Pages hold 10 hits and
    the API fixes the size, so ``page_size`` is not supported; ``page.total``
    is the upstream ``count`` and :attr:`Page.meta` carries the journal
    ``facets`` and the total page count.
    """

    # The path needs its trailing slash: without it the API answers a
    # redirect that the client does not follow by default.
    path = "search/"
    model = SearchDocument
    dialect = PUBTATOR_SEARCH_DIALECT
    batch_size = 0

    get = unsupported_operation(
        "get",
        use="client.export.get() for the annotations of one PMID",
    )
    exists = unsupported_operation(
        "exists",
        use="client.documents.search() with a query to check for hits",
    )


__all__ = ["DocumentsResource"]
