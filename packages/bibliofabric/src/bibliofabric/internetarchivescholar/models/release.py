"""Pydantic models for fatcat release records.

A release is one version of a paper: its identifiers, contributors,
abstracts, references and the bibliographic fields. The shapes follow the
``ReleaseSchema`` family of the API's OpenAPI document (read 2026-12-29)
and 106 live records of 2026-12-29.
"""

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeList, SafeStr


class ReleaseExtid(BaseModel):
    """One identifier of a release.

    ``id_type`` is ``doi``, ``pmid``, ``pmcid``, ``wikidata_qid``,
    ``core_id``, or one of the other lookup types.
    """

    release_id: SafeStr | None = None
    id_type: SafeStr | None = None
    id_value: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class ReleaseContrib(BaseModel):
    """One contributor of a release, in order of ``position``.

    ``raw_name`` is empty for an organization whose name sits in
    ``extra.organization``; ``creator_id`` links a creator record when the
    import resolved one. ``role`` is ``author`` or ``editor``.
    """

    release_id: SafeStr | None = None
    creator_id: SafeStr | None = None
    raw_name: SafeStr | None = None
    given_name: SafeStr | None = None
    surname: SafeStr | None = None
    role: SafeStr | None = None
    raw_affiliation: SafeStr | None = None
    position: int | None = None
    extra: dict[str, Any] | None = None

    model_config = ConfigDict(extra="allow")


class ReleaseAbstract(BaseModel):
    """The abstract text of a release (``mimetype`` ``text/plain``)."""

    release_id: SafeStr | None = None
    sha1: SafeStr | None = None
    content: SafeStr | None = None
    language: SafeStr | None = None
    mimetype: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class ReleaseRef(BaseModel):
    """One reference of a release.

    The keys vary by import source; ``extra`` carries ``doi``,
    ``authors``, and ``volume`` when the source had them.
    """

    key: SafeStr | None = None
    index: int | None = None
    year: int | None = None
    title: SafeStr | None = None
    locator: SafeStr | None = None
    container_name: SafeStr | None = None
    extra: dict[str, Any] | None = None

    model_config = ConfigDict(extra="allow")


class ReleaseCitation(BaseModel):
    """A link from one release to another it cites.

    Shaped after ``ReleaseRefSchema`` of the OpenAPI document. Every live
    record read on 2026-12-29 carried an empty ``citations`` list.
    """

    release_id: SafeStr | None = None
    target_release_id: SafeStr | None = None
    position: int | None = None
    key: SafeStr | None = None
    year: int | None = None
    title: SafeStr | None = None
    locator: SafeStr | None = None
    container_name: SafeStr | None = None
    extra: dict[str, Any] | None = None

    model_config = ConfigDict(extra="allow")


class Release(BaseModel):
    """A fatcat release: one version of a work.

    ``release_type`` is a Crossref type (``article-journal``,
    ``dataset``, ``article``, ``component``, ...), ``release_stage`` is
    ``published`` for every live record read on 2026-12-29, and
    ``license_slug`` is a short licence code such as ``CC-BY``.
    ``extra`` holds the fields of the import source under ``crossref`` or
    ``datacite``.
    """

    id: SafeStr | None = None
    work_id: SafeStr | None = None
    container_id: SafeStr | None = None
    created: datetime | None = None
    updated: datetime | None = None
    extra: dict[str, Any] | None = None
    source: SafeStr | None = None
    hidden_reason: SafeStr | None = None
    hidden_when: datetime | None = None
    title: SafeStr | None = None
    original_title: SafeStr | None = None
    subtitle: SafeStr | None = None
    release_type: SafeStr | None = None
    release_stage: SafeStr | None = None
    release_date: date | None = None
    release_year: int | None = None
    volume: SafeStr | None = None
    issue: SafeStr | None = None
    pages: SafeStr | None = None
    number: SafeStr | None = None
    version: SafeStr | None = None
    publisher: SafeStr | None = None
    language: SafeStr | None = None
    license_slug: SafeStr | None = None
    withdrawn_status: SafeStr | None = None
    extids: SafeList[ReleaseExtid] = []
    contribs: SafeList[ReleaseContrib] = []
    abstracts: SafeList[ReleaseAbstract] = []
    citations: SafeList[ReleaseCitation] = []
    refs: SafeList[ReleaseRef] = []

    model_config = ConfigDict(extra="allow")

    def extid(self, id_type: str) -> str | None:
        """Return the ``id_value`` of the first extid of ``id_type``, or ``None``."""
        for extid in self.extids:
            if extid.id_type == id_type and extid.id_value:
                return extid.id_value
        return None

    @property
    def doi(self) -> str | None:
        """The DOI of the release, or ``None``."""
        return self.extid("doi")

    @property
    def pmid(self) -> str | None:
        """The PubMed id of the release, or ``None``."""
        return self.extid("pmid")

    @property
    def pmcid(self) -> str | None:
        """The PubMed Central id of the release, or ``None``."""
        return self.extid("pmcid")
