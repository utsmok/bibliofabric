"""Typed models for the JUFO API v2 channel schema (``/v2.0/`` routes).

Built from live v2.0 answers (probed 2026-12-04). The schema evolves between
minor versions (the upstream change log records the v2.1 ISBN list change),
so the models absorb the documented wire variants and ignore unknown keys.
"""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field


def _empty_list_to_none(value: object) -> object:
    """Map the empty list the API can send for an absent identified object to None."""
    if isinstance(value, list) and not value:
        return None
    return value


def _none_to_empty(value: object) -> object:
    """Map the ``null`` the API sends for an absent collection to an empty one.

    The upstream change log promises ``null`` or an empty list for missing
    values; old records answer ``null`` for list fields the newer records
    always carry.
    """
    if value is None:
        return []
    return value


def _split_isbn(value: object) -> object:
    """Normalize the ISBN wire forms into a list of prefixes.

    The v2.0 routes serve a semicolon-joined string
    (``"978-3-7720;978-3-8233;"``) and the v2.1 change log describes a JSON
    array; both arrive here as a list of prefixes.
    """
    if isinstance(value, str):
        return [prefix for prefix in value.split(";") if prefix]
    return value


def _parse_level_history(value: object) -> object:
    """Turn the year-to-level mapping into ``{year: level}`` with ``None`` gaps.

    The wire values are digit strings or the empty string for years without
    an assessment.
    """
    if isinstance(value, dict):
        return {
            int(year): None if level in (None, "") else int(level)
            for year, level in value.items()
        }
    return value


IsbnPrefixes = Annotated[list[str] | None, BeforeValidator(_split_isbn)]
LevelHistory = Annotated[dict[int, int | None], BeforeValidator(_parse_level_history)]
Labels = Annotated[dict[str, str], BeforeValidator(_none_to_empty)]
IndexInfo = Annotated[list[str], BeforeValidator(_none_to_empty)]
Panels = Annotated[list[int], BeforeValidator(_none_to_empty)]
Disciplines = Annotated[list["IdentifiedObject"], BeforeValidator(_none_to_empty)]
OtherDisciplines = Annotated[
    dict[str, list[str] | None], BeforeValidator(_none_to_empty)
]

_IgnoreConfig = ConfigDict(extra="ignore")


class IdentifiedObject(BaseModel):
    """A value with a public id and localized labels.

    The upstream uses this shape for the country, the languages, the channel
    type, and the OKM disciplines.
    """

    model_config = _IgnoreConfig

    id: str
    localized_labels: Labels = Field(default_factory=dict)


#: An identified object that can be absent, as ``null`` or an empty list.
OptionalIdentifiedObject = Annotated[
    IdentifiedObject | None, BeforeValidator(_empty_list_to_none)
]


class V2License(BaseModel):
    """License information of the external source block.

    A missing value arrives as ``null`` and the string ``"unknown"`` marks
    information the upstream could not collect; the model keeps both as they
    arrive.
    """

    model_config = _IgnoreConfig

    channel: str | None = None
    sa_accepted: str | None = None
    sa_published: str | None = None


class V2OAInfo(BaseModel):
    """Open-access information of the external source block.

    The string fields take ``yes``/``no``/``unknown`` values and can be
    ``null``; ``open_access_type`` reads ``Open access``, ``Hybrid``, or
    ``unknown``.
    """

    model_config = _IgnoreConfig

    has_apc: str | None = None
    immediate_sa_allowed_accepted: str | None = None
    immediate_sa_allowed_published: str | None = None
    is_diamond_oa: bool | None = Field(None, alias="is_diamondOA")
    is_finelib: bool | None = None
    is_hybrid: bool | None = None
    is_oa: bool | None = None
    is_sa: bool | None = None
    open_access_type: str | None = None


class V2External(BaseModel):
    """Channel information from external sources: indexes, licenses, OA.

    ``level_norway`` is the Norwegian level, ``other_disciplines`` maps an
    external classification to discipline names (its lists can be
    ``null``), and ``volume`` is the publication volume, which the upstream
    serves as ``-1`` when it has no value.
    """

    model_config = _IgnoreConfig

    index_info: IndexInfo = Field(default_factory=list)
    level_norway: int | None = None
    license: V2License | None = None
    oa_info: V2OAInfo | None = None
    other_disciplines: OtherDisciplines = Field(default_factory=dict)
    volume: int | None = None


class V2Channel(BaseModel):
    """One publication channel of the JUFO v2 API.

    Every search hit and every by-id record validates into this one model:
    the v2 search returns full records, not stubs. A record may omit a key
    entirely (the live API dropped ``continues`` on one probed record), so
    every field but ``jufo_id`` and ``title`` defaults to ``None``.
    """

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    jufo_id: int
    title: str
    abbreviation: str | None = None
    continued_by: int | None = None
    continues: int | None = None
    country: OptionalIdentifiedObject = None
    created: datetime | None = None
    external: V2External | None = None
    is_active: bool | None = None
    is_general: bool | None = None
    is_professional: bool | None = None
    is_scientific: bool | None = None
    isbn_prefixes: IsbnPrefixes = Field(None, alias="isbn")
    issn_electronic: str | None = None
    issn_print: str | None = None
    issnl: str | None = None
    language_iso639_2: OptionalIdentifiedObject = None
    language_iso639_3: OptionalIdentifiedObject = None
    level: int | None = None
    level_history: LevelHistory = Field(default_factory=dict)
    level_pending: int | None = None
    modified: datetime | None = None
    okm_disciplines: Disciplines = Field(default_factory=list)
    panels: Panels = Field(default_factory=list)
    publisher_name: str | None = None
    title_details: str | None = None
    title_other: str | None = None
    type: IdentifiedObject | None = None
    website: str | None = None
    year_end: int | None = None
    year_start: int | None = None


__all__ = [
    "IdentifiedObject",
    "V2Channel",
    "V2External",
    "V2License",
    "V2OAInfo",
]
