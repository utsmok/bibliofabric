"""Constants and identifier helpers of the signposting resolver.

The resolver has no base URL of its own: every landing page URL arrives with
the call. The one fixed host is the DOI proxy at ``https://doi.org``, used
to resolve a DOI to its landing page before the signposting lookup.
"""

import re
from urllib.parse import quote, unquote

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

#: A bare DOI name, mirroring the rule of ``bibliofabric.doi.dialect``.
_DOI_BODY = re.compile(r"10\.\d{4,9}/\S(?:.*\S)?")

#: Path prefixes and schemes that wrap a bare DOI.
_DOI_URL_PREFIXES = (
    "https://doi.org/",
    "http://doi.org/",
    "https://dx.doi.org/",
    "http://dx.doi.org/",
)

#: Wrappers that carry the bare DOI literally.
_DOI_NAME_PREFIXES = ("info:doi:", "doi:")

#: Characters of a DOI that travel unescaped in the URL path.
_DOI_PATH_SAFE = "/:;@&=!$'()*-._~"


def normalize_doi(value: str) -> str:
    """Return the bare DOI for a DOI, DOI URL, or ``doi:`` string.

    Accepts ``10.1038/nature12373``, ``https://doi.org/10.1038/nature12373``,
    and ``doi:10.1038/nature12373``. Anything else raises
    :class:`bibliofabric.exceptions.ConfigurationError`. The rule mirrors
    :func:`bibliofabric.doi.dialect.normalize_doi`.
    """
    text = value.strip()
    lowered = text.lower()
    for prefix in _DOI_URL_PREFIXES:
        if lowered.startswith(prefix):
            rest = text[len(prefix) :]
            text = unquote(rest.partition("#")[0].partition("?")[0]).strip()
            break
    for prefix in _DOI_NAME_PREFIXES:
        if lowered.startswith(prefix):
            text = text[len(prefix) :].strip()
            break
    if not _DOI_BODY.fullmatch(text):
        raise ConfigurationError(
            f"Not a DOI name (expected 10.<registrant>/<suffix>): {value!r}."
        )
    return text


def doi_path(doi: str) -> str:
    """Return ``doi`` percent-encoded for the path of a doi.org URL.

    The DOI ``10.1000/res#test`` becomes ``10.1000/res%23test``, the form
    the proxy resolves.
    """
    return quote(doi, safe=_DOI_PATH_SAFE)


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
