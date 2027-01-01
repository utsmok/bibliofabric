"""Filter criteria for the re3data v40 list route.

The route takes ``query`` (free text) plus array filters that repeat one
``<name>[]`` parameter per value, for example ``countries[]=NZL``. Multiple
values of one filter intersect (a repository must match every value). Without
any filter, the route returns the full catalog at HTTP 200 and silently
ignores unknown filter keys.

Values follow the re3data vocabularies: ``countries`` takes ISO 3166-1
alpha-3 codes (``NZL``, ``DEU``), ``subjects`` takes the schema 4.0 DFG
subject notations (``11204``), and ``types`` takes the repository type
vocabulary (``institutional``, ``disciplinary``, and others). The full
filter list of the route (``dataUploads[]``, ``pidSystems[]``, and 30 more)
travels through the raw ``params=`` mapping of ``search()``.
"""

from pydantic import BaseModel, ConfigDict

from bibliofabric.filters import StrFilter


class Re3dataFilters(BaseModel):
    """The three array filters of the list route.

    Each field takes one value or a sequence of values; a sequence repeats
    the parameter once per value. Unknown extra fields pass through as
    further ``name[]``/``name`` parameters, so the 30-odd array filters the
    route documents stay reachable without model changes.
    """

    countries: StrFilter = None
    subjects: StrFilter = None
    types: StrFilter = None

    model_config = ConfigDict(extra="allow", populate_by_name=True)


__all__ = ["Re3dataFilters"]
