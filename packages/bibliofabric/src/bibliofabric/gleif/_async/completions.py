"""Clients for the GLEIF completion routes.

Both routes answer unpaged suggestion lists. The search term travels in
``q``, and the searchable field is a required filter model field, so a
call without it fails before the request goes out.
"""

from bibliofabric import Resource, unsupported_operation

from ..dialect import GLEIF_COMPLETIONS_DIALECT
from ..models import Autocompletion, FuzzyCompletion


class AutocompletionsResource(Resource[Autocompletion]):
    """Client for the ``/autocompletions`` endpoint.

    ``search()`` sends ``q`` and the ``field`` filter and returns one page
    of suggestions with their ``<b>`` highlighting.
    """

    path = "autocompletions"
    model = Autocompletion
    dialect = GLEIF_COMPLETIONS_DIALECT
    batch_size = 0

    get = unsupported_operation("get", use="search()")
    exists = unsupported_operation("exists", use="search()")
    count = unsupported_operation("count", use="search()")


class FuzzyCompletionsResource(Resource[FuzzyCompletion]):
    """Client for the ``/fuzzycompletions`` endpoint.

    ``search()`` returns statistically similar values; follow the
    ``lei-records`` relationship of a suggestion for the full record.
    """

    path = "fuzzycompletions"
    model = FuzzyCompletion
    dialect = GLEIF_COMPLETIONS_DIALECT
    batch_size = 0

    get = unsupported_operation("get", use="search()")
    exists = unsupported_operation("exists", use="search()")
    count = unsupported_operation("count", use="search()")


__all__ = ["AutocompletionsResource", "FuzzyCompletionsResource"]
