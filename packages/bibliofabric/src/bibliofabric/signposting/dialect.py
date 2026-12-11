"""Constants and identifier helpers of the signposting resolver.

The resolver has no base URL of its own: every landing page URL arrives with
the call. The one fixed host is the DOI proxy at ``https://doi.org``, used
to resolve a DOI to its landing page before the signposting lookup.
"""

from bibliofabric.doi.dialect import doi_path, normalize_doi
from bibliofabric.exceptions import ConfigurationError

#: The DOI System proxy server, used for DOI resolution only.
DOI_BASE_URL = "https://doi.org"

#: The JSON link set serialization of RFC 9264.
LINKSET_JSON = "application/linkset+json"

#: The HTTP-Link-shaped link set serialization of RFC 9264.
LINKSET_TEXT = "application/linkset"

#: Media types a link set answer may carry that parse as the JSON form.
#: Dataverse serves the link set document as ``application/json`` although
#: the ``linkset`` link advertises ``application/linkset+json``.
JSON_LINKSET_MEDIA_TYPES = frozenset(
    {LINKSET_JSON, "application/json", "application/ld+json"}
)

#: Upper bound on redirect hops before the resolver gives up.
MAX_REDIRECTS = 10

#: ``normalize_doi`` and ``doi_path`` come from :mod:`bibliofabric.doi.dialect`
#: (imported above), so both clients follow one DOI rule.


def landing_url(value: str) -> str:
    """Validate a caller-supplied landing page URL.

    Accepts absolute ``http`` and ``https`` URLs and rejects anything else,
    because the resolver sends the URL as given. A value that is also
    usable as a DOI (``10.x/y`` or a ``doi:`` string) raises
    :class:`bibliofabric.exceptions.ConfigurationError` with a pointer to
    :meth:`SignpostingClient.resolve_doi`.
    """
    text = value.strip()
    lowered = text.lower()
    if not lowered.startswith(("http://", "https://")):
        raise ConfigurationError(
            f"Not an absolute http(s) landing page URL: {value!r}. "
            "Pass DOIs to resolve_doi()."
        )
    return text


__all__ = [
    "DOI_BASE_URL",
    "JSON_LINKSET_MEDIA_TYPES",
    "LINKSET_JSON",
    "LINKSET_TEXT",
    "MAX_REDIRECTS",
    "doi_path",
    "landing_url",
    "normalize_doi",
]
