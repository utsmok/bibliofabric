"""Filter model for the NASA ADS search API.

ADS filters its search results with Solr ``fq`` parameters, each one a
``field:value`` query with the same syntax as ``q``. One model field becomes
one ``fq`` entry; a sequence becomes ``field:(a OR b OR c)``. Extra fields
are allowed, so filters this model does not know yet stay usable.
"""

from pydantic import BaseModel, ConfigDict

from bibliofabric.filters import IntFilter, StrFilter

_SharedConfig = ConfigDict(extra="allow", populate_by_name=True)


class RecordFilters(BaseModel):
    """Filter criteria for the records search.

    Values follow the Solr query syntax of the ``q`` parameter: a ``year``
    range reads ``"2012 TO 2013"`` and goes on the wire bracketed, as
    ``year:[2012 TO 2013]``; a citation floor reads ``">100"``; a phrase
    needs its quotes, as in ``'Spergel, D.'``.
    """

    model_config = _SharedConfig

    database: StrFilter = None
    """``astronomy``, ``physics``, or ``general``."""
    property: StrFilter = None
    """Record flags such as ``refereed`` or ``openaccess``."""
    doctype: StrFilter = None
    bibstem: StrFilter = None
    """Journal abbreviation such as ``ApJ``."""
    year: IntFilter = None
    pubdate: StrFilter = None
    first_author: StrFilter = None
    author: StrFilter = None
    doi: StrFilter = None
    bibcode: StrFilter = None
    citation_count: IntFilter = None
    read_count: IntFilter = None


__all__ = ["RecordFilters"]
