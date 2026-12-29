"""Identifiers of OSF projects found in the wild.

OSF API v2 calls a project and a component a node, and addresses each by a
five-character GUID that doubles as its node id. The same GUID appears in
``osf.io/<id>`` page URLs and in the DOIs of OSF registrations and of
preprints hosted on OSF, PsyArXiv, and SocArXiv (``10.17605/osf.io/<id>``).
A DOI under any other registrant never names an OSF GUID. The rule and the
four prefixes come from fetchpdf's ``retrieval/supplement_index.py``, whose
``osf_id_from_doi`` notes that a bare five-character suffix read on any DOI
turned ``10.2307/40001`` into a GUID.
"""

import re
from urllib.parse import urlsplit

from bibliofabric.exceptions import ConfigurationError

#: Registrants whose DOIs name OSF GUIDs: OSF itself (projects and
#: registrations), OSF Preprints, PsyArXiv, SocArXiv.
OSF_DOI_PREFIXES = ("10.17605/", "10.31219/", "10.31234/", "10.31235/")

_OSF_HOSTS = frozenset({"osf.io", "www.osf.io"})
_DOI_HOSTS = frozenset({"doi.org", "www.doi.org", "dx.doi.org", "osfdoi.org"})
_GUID = re.compile(r"[a-z0-9]{5}")
#: The GUID behind ``osf.io/``, not followed by a version suffix (``_v1``).
_OSF_IO = re.compile(r"osf\.io/([a-z0-9]{5})(?![a-z0-9_])")


def osf_guid(value: str) -> str:
    """Return the five-character OSF GUID behind ``value``.

    Accepts a bare GUID (``ezcuj``), an ``osf.io`` page URL
    (``https://osf.io/ezcuj/``, scheme optional), and a DOI under an OSF
    registrant (``10.17605/osf.io/ezcuj`` or ``10.17605/ezcuj``), also as a
    ``doi.org`` or ``osfdoi.org`` URL or with a ``doi:`` prefix. The value
    is lowercased first, because OSF itself spells the GUID in upper case
    in the DOI of a project's ``custom_citation``. Anything else raises
    :class:`ConfigurationError`: a DOI outside the four registrants never
    names a GUID, even when its last segment has five characters.
    """
    text = str(value).strip()
    host, slash, _ = text.partition("/")
    if "://" in text or (slash and host.lower() in _OSF_HOSTS | _DOI_HOSTS):
        parts = urlsplit(text if "://" in text else f"https://{text}")
        path = parts.path.strip("/")
        if parts.hostname in _OSF_HOSTS:
            text = path.split("/", 1)[0]
        elif parts.hostname in _DOI_HOSTS:
            text = path
        else:
            raise ConfigurationError(
                f"Cannot read an OSF GUID from {value!r}; pass the GUID, an "
                "osf.io URL, or a DOI under an OSF registrant."
            )
    text = text.lower().removeprefix("doi:")
    if text.startswith(OSF_DOI_PREFIXES):
        embedded = _OSF_IO.search(text)
        if embedded:
            return embedded.group(1)
        text = text.partition("/")[2]
    if _GUID.fullmatch(text):
        return text
    raise ConfigurationError(
        f"Cannot read an OSF GUID from {value!r}; pass the five-character "
        "GUID, an osf.io URL, or a DOI under {', '.join(OSF_DOI_PREFIXES)}"
        " (any other DOI names no OSF resource)."
    )


__all__ = ["OSF_DOI_PREFIXES", "osf_guid"]
