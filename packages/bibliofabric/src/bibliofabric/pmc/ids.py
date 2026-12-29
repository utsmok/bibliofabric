"""Identifier helpers of the PMC ID Converter.

The converter takes one id type per request and echoes every requested id as
``requested-id``. These functions tell the type of an id from its shape the
way the upstream does, normalize each type, and read the number out of a
PMCID for the bucket routes.
"""

import re
from typing import Literal

from bibliofabric.exceptions import ConfigurationError
from bibliofabric.ids import is_doi, normalize_doi, normalize_pmcid, normalize_pmid

IdType = Literal["pmcid", "pmid", "doi", "mid"]
"""Values of the ``idtype`` parameter: a PubMed Central id, a PubMed id, a
DOI, or a manuscript id (``NIHMS236863``)."""

_PMCID = re.compile(r"^PMC\d+(?:\.\d+)?$", re.IGNORECASE)
"""``PMC1234567``, with an optional version suffix (``PMC1234567.2``)."""

_PMID = re.compile(r"^\d+$")

_PMCID_TEXT = re.compile(
    r"^(?:https?://(?:pmc\.ncbi\.nlm\.nih\.gov|www\.ncbi\.nlm\.nih\.gov/pmc)"
    r"/articles/)?PMC\d+(?:\.\d+)?/?$",
    re.IGNORECASE,
)
"""A PMCID as a caller writes it: with its ``PMC`` prefix, optionally behind
its article URL. Bare digits are not a PMCID here; :func:`normalize_pmcid`
would add the prefix and turn a PMID into one."""

_MID = re.compile(r"^[A-Z]+\d+$", re.IGNORECASE)
"""A manuscript id: letters for the submission system, then digits."""

_PMCID_NUMBER = re.compile(r"^PMC(\d+)$", re.IGNORECASE)


def detect_id_type(value: str) -> IdType:
    """Return the id type the shape of ``value`` shows.

    A DOI (bare or through a resolver URL) is ``doi``; a ``PMC`` id or its
    ``pmc.ncbi.nlm.nih.gov/articles/`` URL is ``pmcid``; letters followed by
    digits is ``mid``; bare digits are ``pmid``, the upstream default, because
    a PMCID without its prefix would read as a PMID.

    Raises:
        ConfigurationError: No known shape matches ``value``.
    """
    text = value.strip()
    if is_doi(text):
        return "doi"
    if _PMCID_TEXT.match(text):
        return "pmcid"
    if _MID.match(text):
        return "mid"
    if _PMID.match(normalize_pmid(text)):
        return "pmid"
    raise ConfigurationError(
        f"{value!r} is not an id the PMC ID Converter reads: pass a PMCID "
        "(PMC1234567), a PMID, a DOI, or a manuscript id (NIHMS236863)."
    )


def normalize_id(value: str, id_type: IdType) -> str:
    """Return ``value`` in the spelling the converter is sent for ``id_type``.

    DOIs lose a resolver prefix and their case, PMCIDs keep the ``PMC`` prefix
    in upper case, PMIDs are bare digits, and manuscript ids are upper case.

    Raises:
        ConfigurationError: ``value`` is not an id of ``id_type``.
    """
    text = value.strip()
    if id_type == "doi":
        doi = normalize_doi(text)
        if not is_doi(doi):
            raise ConfigurationError(f"{value!r} is not a DOI.")
        return doi
    if id_type == "pmcid":
        pmcid = normalize_pmcid(text)
        if not _PMCID.match(pmcid):
            raise ConfigurationError(f"{value!r} is not a PMCID such as PMC1234567.")
        return pmcid
    if id_type == "pmid":
        pmid = normalize_pmid(text)
        if not _PMID.match(pmid):
            raise ConfigurationError(f"{value!r} is not a PMID (a number).")
        return pmid
    mid = text.upper()
    if not _MID.match(mid):
        raise ConfigurationError(
            f"{value!r} is not a manuscript id such as NIHMS236863."
        )
    return mid


def pmcid_number(value: str) -> str:
    """Return the digits of a PMCID (``PMC1817752`` becomes ``1817752``).

    The bucket names its folders ``PMC<number>.<version>/``, and a version
    suffix on the id has no meaning there.

    Raises:
        ConfigurationError: ``value`` is not a PMCID without a version.
    """
    match = _PMCID_NUMBER.match(normalize_pmcid(value))
    if match is None:
        raise ConfigurationError(
            f"{value!r} is not a PMCID such as PMC1234567 (without a version)."
        )
    return match.group(1)


__all__ = ["IdType", "detect_id_type", "normalize_id", "pmcid_number"]
