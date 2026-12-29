"""Identifiers of Mendeley Data datasets.

Every dataset has a short lowercase id (``2ysyhzww6t``) and a DOI under the
Mendeley Data prefix. The DOI comes in two forms: ``10.17632/<id>`` names
the dataset and ``10.17632/<id>.<version>`` names one published version.
The JSON routes take the bare id only; a DOI in the path answers HTTP 400.
"""

import re
from typing import NamedTuple
from urllib.parse import unquote, urlsplit

from bibliofabric.exceptions import ConfigurationError

#: DOI prefix of every Mendeley Data dataset.
MENDELEY_DATA_DOI_PREFIX = "10.17632/"

_DATASET_ID = re.compile(r"[a-z0-9]+")
_SITE_HOSTS = frozenset({"data.mendeley.com", "www.data.mendeley.com"})
_DOI_HOSTS = frozenset({"doi.org", "www.doi.org", "dx.doi.org"})


class MendeleyDataDoi(NamedTuple):
    """The dataset id and version behind a Mendeley Data DOI.

    ``version`` is ``None`` for the unversioned form. ``doi`` rebuilds the
    unversioned DOI and ``versioned_doi`` the versioned one, or ``None``
    when no version is known.
    """

    dataset_id: str
    version: int | None

    @property
    def doi(self) -> str:
        """Return the unversioned DOI ``10.17632/<id>``."""
        return f"{MENDELEY_DATA_DOI_PREFIX}{self.dataset_id}"

    @property
    def versioned_doi(self) -> str | None:
        """Return ``10.17632/<id>.<version>``, or ``None`` without a version."""
        if self.version is None:
            return None
        return f"{self.doi}.{self.version}"


def _id_and_version(
    id_segment: str, version_segment: str | None, value: str
) -> MendeleyDataDoi:
    """Validate the id and version segments of a DOI or a site URL."""
    dataset_id = id_segment.lower()
    if not _DATASET_ID.fullmatch(dataset_id):
        raise ConfigurationError(
            f"{value!r} is not a Mendeley Data dataset: expected "
            f"{MENDELEY_DATA_DOI_PREFIX}<id>[.<version>], got the id {id_segment!r}."
        )
    version: int | None = None
    if version_segment:
        if not version_segment.isdigit() or int(version_segment) < 1:
            raise ConfigurationError(
                f"{value!r} is not a Mendeley Data dataset: the version "
                f"{version_segment!r} is not a positive integer."
            )
        version = int(version_segment)
    return MendeleyDataDoi(dataset_id, version)


def _split_url(value: str) -> tuple[str | None, str]:
    """Return the host and the decoded path without its leading slash."""
    parts = urlsplit(value)
    return parts.hostname, unquote(parts.path).lstrip("/")


def normalize_mendeley_data_doi(value: str) -> MendeleyDataDoi:
    """Return the dataset id and version behind ``value``.

    Accepts both DOI forms (``10.17632/2ysyhzww6t`` and
    ``10.17632/2ysyhzww6t.2``), the ``doi:`` spelling, a doi.org URL of
    either, and the dataset pages of the site
    (``https://data.mendeley.com/datasets/2ysyhzww6t`` and
    ``https://data.mendeley.com/datasets/2ysyhzww6t/2``). Ids and DOIs are
    case-insensitive, so the id comes back lowercased. Anything else raises
    :class:`ConfigurationError`.
    """
    text = str(value).strip()
    if "://" in text:
        host, path = _split_url(text)
        if host in _SITE_HOSTS:
            kind, _, rest = path.partition("/")
            if kind == "datasets" and rest:
                id_segment, _, version_segment = rest.partition("/")
                return _id_and_version(id_segment, version_segment or None, value)
        elif host in _DOI_HOSTS:
            text = f"doi:{path}"
        else:
            text = ""
    if text.lower().startswith("doi:"):
        text = text[4:]
    prefix, _, suffix = text.lower().partition("/")
    if prefix != "10.17632" or not suffix or "/" in suffix:
        raise ConfigurationError(
            f"{value!r} is not a Mendeley Data DOI (expected "
            f"{MENDELEY_DATA_DOI_PREFIX}<id> or {MENDELEY_DATA_DOI_PREFIX}<id>.<version>)."
        )
    id_segment, _, version_segment = suffix.partition(".")
    return _id_and_version(id_segment, version_segment or None, value)


def normalize_dataset_id(value: str) -> str:
    """Return the bare lowercase dataset id behind ``value``.

    Accepts the bare id (``2ysyhzww6t``, any case) and the dataset page of
    the site without a version
    (``https://data.mendeley.com/datasets/2ysyhzww6t``). A DOI or a site
    URL with a version carries more than an id, so both raise
    :class:`ConfigurationError` with a pointer to the DOI lookup.
    """
    text = str(value).strip()
    if "://" in text:
        host, path = _split_url(text)
        kind, _, rest = path.partition("/")
        if host not in _SITE_HOSTS or kind != "datasets" or not rest:
            raise ConfigurationError(
                f"Cannot read a Mendeley Data dataset id from {value!r}; pass the bare "
                "id or a data.mendeley.com/datasets/<id> URL."
            )
        text = rest
    if text.lower().startswith("doi:") or "/" in text:
        raise ConfigurationError(
            f"{value!r} carries a DOI or a version; look it up with get_by_doi(), "
            "which reads the dataset id and the version from both DOI forms and "
            "from dataset page URLs."
        )
    dataset_id = text.lower()
    if not _DATASET_ID.fullmatch(dataset_id):
        raise ConfigurationError(
            f"{value!r} is not a Mendeley Data dataset id (expected lowercase "
            "letters and digits, for example 2ysyhzww6t)."
        )
    return dataset_id


__all__ = [
    "MENDELEY_DATA_DOI_PREFIX",
    "MendeleyDataDoi",
    "normalize_dataset_id",
    "normalize_mendeley_data_doi",
]
