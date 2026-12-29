"""Identifiers of PANGAEA datasets.

Every published dataset has a PANGAEA number and a DOI under the PANGAEA
prefix, ``10.1594/PANGAEA.<number>``. The DOI landing route answers the DOI
in upper case only: a lower-case DOI answers 301 to the upper-case URL
(measured 2026-12-29), so the client always builds the upper-case form
itself. Records that are not yet published carry a number but no DOI.
"""

import re

from bibliofabric.exceptions import ConfigurationError

#: DOI prefix of every PANGAEA dataset; the registrar spells it in upper case.
PANGAEA_DOI_PREFIX = "10.1594/PANGAEA."

#: The identifier the OAI-PMH provider uses for a dataset, as a format string.
OAI_IDENTIFIER_FORMAT = "oai:pangaea.de:doi:{doi}"

_NUMBER = re.compile(r"(?:PANGAEA\.)?(\d+)", re.IGNORECASE)
_DOI = re.compile(
    r"^(?:https?://(?:(?:dx\.)?doi\.org|doi\.pangaea\.de)/)?"
    r"10\.1594/PANGAEA\.(\d+)(?:[/?#].*)?$",
    re.IGNORECASE,
)


def pangaea_number(value: str | int) -> int:
    """Return the PANGAEA number behind a dataset id.

    ``value`` is a number (``962980``, ``"PANGAEA.962980"``), a DOI in any
    case (``10.1594/PANGAEA.962980``), or such a DOI as a ``doi.org`` or
    ``doi.pangaea.de`` URL, with or without a query string or fragment.

    Raises:
        ConfigurationError: ``value`` has none of these shapes.
    """
    text = str(value).strip()
    match = _NUMBER.fullmatch(text)
    if match is not None:
        return int(match.group(1))
    match = _DOI.fullmatch(text)
    if match is None:
        raise ConfigurationError(
            f"{value!r} is not a PANGAEA dataset id: pass the number, the DOI "
            f"({PANGAEA_DOI_PREFIX}<number>), or a DOI URL."
        )
    return int(match.group(1))


def pangaea_doi(value: str | int) -> str:
    """Return the upper-case DOI of the dataset ``value`` names."""
    return f"{PANGAEA_DOI_PREFIX}{pangaea_number(value)}"


def oai_identifier(value: str | int) -> str:
    """Return the OAI-PMH identifier of the dataset ``value`` names."""
    return OAI_IDENTIFIER_FORMAT.format(doi=pangaea_doi(value))


__all__ = [
    "OAI_IDENTIFIER_FORMAT",
    "PANGAEA_DOI_PREFIX",
    "oai_identifier",
    "pangaea_doi",
    "pangaea_number",
]
