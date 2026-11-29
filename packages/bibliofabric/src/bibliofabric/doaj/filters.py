"""Query builders for the DOAJ search routes.

DOAJ carries the search query in the path and reads an Elasticsearch query
string. The helpers build the fielded clauses for the two identifier
lookups the package wraps. Field names use the DOAJ short forms (`issn`,
`doi`, `title`, `publisher`, `license`, `abstract`); the `.exact` suffix
matches the stored spelling on any other string field.
"""

import re

from bibliofabric.exceptions import ConfigurationError
from bibliofabric.ids import is_doi, normalize_doi, normalize_issn

_ISSN_SHAPE = re.compile(r"^\d{4}-\d{3}[\dX]$")
_LUCENE_SPECIALS = '\\+-&|!(){}[]^"~*?:<>= '


def issn_query(issn: str) -> str:
    """Return the `issn:` clause for a journal ISSN.

    Accepts the grouped (``1932-6203``) and the compact (``19326203``)
    spelling and an ISSN URL such as
    ``https://portal.issn.org/resource/ISSN/1932-6203``. Anything that does
    not normalize to an ISSN shape raises ``ConfigurationError``. The clause
    matches the print and the electronic ISSN of a journal, because DOAJ
    indexes both in one field.
    """
    normalized = normalize_issn(issn)
    if not _ISSN_SHAPE.match(normalized):
        raise ConfigurationError(f"not a recognizable ISSN: {issn!r}")
    return f"issn:{normalized}"


def doi_query(doi: str) -> str:
    """Return the `doi:` clause for an article DOI.

    Accepts a bare DOI (``10.3389/fpubh.2020.00115``) and a DOI URL. Lucene
    special characters are quoted with a backslash (``10.1002/(sici)...``
    keeps its parentheses and colons), because a bare one of them changes
    the query meaning and DOAJ answers such a query with HTTP 400. DOAJ
    escapes the forward slash of a DOI itself, so the slash stays plain.
    A value that does not look like a DOI raises ``ConfigurationError``.
    """
    normalized = normalize_doi(doi)
    if not is_doi(normalized):
        raise ConfigurationError(f"not a recognizable DOI: {doi!r}")
    quoted = "".join(
        f"\\{char}" if char in _LUCENE_SPECIALS else char for char in normalized
    )
    return f"doi:{quoted}"


__all__ = ["doi_query", "issn_query"]
