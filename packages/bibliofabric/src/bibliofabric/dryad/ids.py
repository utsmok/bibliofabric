"""Normalization of Dryad identifiers found in the wild.

Dryad datasets carry DOIs in the Dryad prefix (``10.5061/dryad.<suffix>``).
The API paths take them as ``doi:10.5061/dryad.<suffix>``, URL-encoded
(``doi%3A10.5061%2Fdryad.<suffix>``). Version ids and file ids are integers.
"""

from urllib.parse import unquote, urlsplit

from bibliofabric.exceptions import ConfigurationError

_DOI_PREFIX = "10.5061/dryad."
_DRYAD_HOSTS = frozenset({"datadryad.org", "www.datadryad.org"})
_DOI_HOSTS = frozenset({"doi.org", "www.doi.org"})


def normalize_dryad_doi(value: str) -> str:
    """Return the ``doi:10.5061/dryad.<suffix>`` spelling behind ``value``.

    Accepts the bare DOI (``10.5061/dryad.7rh4625``), the API spelling
    (``doi:10.5061/dryad.7rh4625``), a ``doi.org`` URL of the DOI, and
    datadryad.org URLs (``https://datadryad.org/dataset/doi:10.5061/
    dryad.7rh4625``, ``https://datadryad.org/datasets/doi%3A10.5061%2F
    dryad.7rh4625``, and the legacy ``https://datadryad.org/dryad.7rh4625``).
    DOIs are case-insensitive, so the answer is lowercased. A value outside
    the Dryad prefix raises :class:`ConfigurationError`.
    """
    text = str(value).strip()
    if text.lower().startswith("doi:"):
        text = text[4:]
    if "://" in text:
        parts = urlsplit(text)
        if parts.hostname not in _DRYAD_HOSTS | _DOI_HOSTS:
            raise ConfigurationError(
                f"Cannot read a Dryad DOI from {value!r}; pass the DOI, a "
                "doi:10.5061 spelling, or a doi.org or datadryad.org URL."
            )
        path = unquote(parts.path).strip("/")
        segments = [segment for segment in path.split("/") if segment]
        while segments and segments[0].lower() in ("dataset", "datasets"):
            segments = segments[1:]
        text = ""
        for index, segment in enumerate(segments):
            if segment.lower().startswith(("doi:", "10.5061", "dryad.")):
                text = "/".join(segments[index:])
                break
        if not text:
            raise ConfigurationError(
                f"Cannot read a Dryad DOI from the path {parts.path!r}."
            )
        if text.lower().startswith("doi:"):
            text = text[4:]
        if text.lower().startswith("dryad."):
            text = f"{_DOI_PREFIX}{text[len('dryad.') :]}"
    text = text.strip().lower()
    if not text.startswith(_DOI_PREFIX):
        raise ConfigurationError(
            f"{value!r} is not a Dryad DOI (expected {_DOI_PREFIX}<suffix>)."
        )
    suffix = text[len(_DOI_PREFIX) :]
    if not suffix or any(char.isspace() for char in suffix) or "/" in suffix:
        raise ConfigurationError(
            f"{value!r} is not a Dryad DOI (expected {_DOI_PREFIX}<suffix>)."
        )
    return f"doi:{text}"


__all__ = ["normalize_dryad_doi"]
