"""Pydantic models for the JCT published data and ``/calculate`` API.

The CSV models keep every cell as a verbatim string (empty cells stay
``""``), because journal-browser lands the sheet bytes and stores the
row values before any normalization. The ``/calculate`` models use
``extra="allow"`` so callers can inspect or archive the full JSON payload.
"""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class AgreementIndexEntry(BaseModel):
    """One row of the Transformative Agreement Index CSV.

    An agreement that defines several classes of relationships between
    institutions and journals lists one row per relationship group, so
    an ``esac_id`` can appear more than once with a different
    ``relationship`` and a different sheet URL. ``data_url`` is empty
    for the rare row cOAlition S publishes without a sheet (one live
    row on 2026-12-09, ``iop2026tubitak``); such a row cannot be
    fetched.
    """

    esac_id: str = Field(default="", alias="ESAC ID")
    relationship: str = Field(default="", alias="Relationship")
    end_date: str = Field(default="", alias="End Date")
    ca_only: str = Field(default="", alias="C/A Only")
    data_url: str = Field(default="", alias="Data URL")
    last_reviewed: str = Field(default="", alias="Last Reviewed")


class AgreementSheetRow(BaseModel):
    """One cross-product row of an agreement sheet CSV.

    The sheet is a journals x institutions cross product: columns 1 to
    5 describe the journal, columns 6 to 9 the institution, and each
    row pairs one journal with one institution. All fields are the
    verbatim cells; blank and not-applicable cells are ``""`` (a sheet
    mostly carries the online ISSN and leaves the print ISSN and the
    ``Last Seen`` dates empty).
    """

    journal_name: str = Field(default="", alias="Journal Name")
    issn_print: str = Field(default="", alias="ISSN (Print)")
    issn_online: str = Field(default="", alias="ISSN (Online)")
    journal_first_seen: str = Field(default="", alias="Journal First Seen")
    journal_last_seen: str = Field(default="", alias="Journal Last Seen")
    institution_name: str = Field(default="", alias="Institution Name")
    ror_id: str = Field(default="", alias="ROR ID")
    institution_first_seen: str = Field(default="", alias="Institution First Seen")
    institution_last_seen: str = Field(default="", alias="Institution Last Seen")


class AgreementSheet(BaseModel):
    """One agreement sheet: the raw bytes plus the validated rows.

    ``content`` is the exact response body, for callers that land the
    sheet before parsing. ``rows`` is the validated cross-product; the
    verbatim evidence for every value is ``content``, not ``rows``.
    """

    url: str
    content: bytes
    rows: list[AgreementSheetRow]


class AgreementIndex(BaseModel):
    """The fetched Transformative Agreement Index: raw bytes plus the rows.

    ``url`` is :data:`~bibliofabric.jct.dialect.JCT_INDEX_URL`,
    ``content`` is the exact response body (the verbatim evidence for
    every value), and ``rows`` the validated
    :class:`AgreementIndexEntry` records in sheet order.
    """

    url: str
    content: bytes
    rows: list[AgreementIndexEntry]


class JctLogEntry(BaseModel):
    """One structured rule evaluation log entry inside a route result."""

    model_config = ConfigDict(extra="allow")

    code: str = ""
    parameters: dict[str, Any] = Field(default_factory=dict)


class JctRouteResult(BaseModel):
    """Compliance evaluation for one JCT route (``fully_oa``, ``ta``, ``self_archiving``, ``tj``)."""

    model_config = ConfigDict(extra="allow")

    route: str = ""
    compliant: str = ""
    issn: list[str] = Field(default_factory=list)
    ror: str | list[str] | None = None
    funder: str | None = None
    qualifications: list[dict[str, Any]] = Field(default_factory=list)
    log: list[JctLogEntry] = Field(default_factory=list)


class JctCalculateRequest(BaseModel):
    """Echoed request metadata from ``/calculate``."""

    model_config = ConfigDict(extra="allow")

    started: int | None = None
    ended: int | None = None
    took: int | None = None
    journal: list[dict[str, Any]] = Field(default_factory=list)
    funder: list[dict[str, Any]] = Field(default_factory=list)
    institution: list[dict[str, Any]] = Field(default_factory=list)
    checks: list[str] = Field(default_factory=list)


class JctCalculation(BaseModel):
    """Response from ``GET https://api.journalcheckertool.org/calculate``."""

    model_config = ConfigDict(extra="allow")

    request: JctCalculateRequest | None = None
    compliant: bool | None = None
    results: list[JctRouteResult] = Field(default_factory=list)


__all__ = [
    "AgreementIndex",
    "AgreementIndexEntry",
    "AgreementSheet",
    "AgreementSheetRow",
    "JctCalculateRequest",
    "JctCalculation",
    "JctLogEntry",
    "JctRouteResult",
]
