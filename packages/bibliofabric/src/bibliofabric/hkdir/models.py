"""Pydantic models for the DBH publication-channel tables (850 to 853).

The wire keys carry spaces and Norwegian letters (``"Tidsskrift id"``,
``"Nivå 2026"``), so every field uses the wire name as its pydantic alias.
The per-year ``Nivå <year>`` columns of tables 850 and 851 change as HK-dir
adds years; ``extra="allow"`` absorbs them and the :attr:`levels` property
gathers them into one mapping.
"""

import re
from collections.abc import Mapping
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

#: ``Nivå 2026`` and the like on tables 850 and 851.
_LEVEL_KEY = re.compile(r"^Nivå (\d{4})$")


def _blank_to_none(value: object) -> object:
    """Map the empty-string cells of the CSV answers to ``None``."""
    return None if value == "" else value


def _one_to_true(value: object) -> object:
    """Read the ``"0"``/``"1"`` active flag of the wire as a boolean."""
    if value in ("1", 1, True):
        return True
    if value in ("0", 0, "", None):
        return False
    return value


OptionalStr = Annotated[str | None, BeforeValidator(_blank_to_none)]


class _ChannelBase(BaseModel):
    """Shared columns of tables 850 (forlag) and 851 (tidsskrift)."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    original_tittel: str = Field(alias="Original tittel")
    sist_endret: str = Field(alias="Sist endret")
    internasjonal_tittel: OptionalStr = Field(
        default=None, alias="Internasjonal tittel"
    )
    aktiv: Annotated[bool, BeforeValidator(_one_to_true)] = Field(
        default=False, alias="Aktiv"
    )
    url: OptionalStr = Field(default=None, alias="Url")

    @property
    def levels(self) -> Mapping[int, str]:
        """The per-year publication level, keyed by year.

        Reads the ``Nivå <year>`` columns the answer carries as extra
        fields. Levels are ``"0"``, ``"1"``, ``"2"``, or ``""``; years the
        answer reports as JSON ``null`` are absent from the mapping.
        """
        if not self.model_extra:
            return {}
        found: dict[int, str] = {}
        for key, value in self.model_extra.items():
            match = _LEVEL_KEY.match(key)
            if match and value is not None:
                found[int(match.group(1))] = str(value)
        return found


class Publisher(_ChannelBase):
    """One publisher (forlag) of DBH table 850."""

    forlag_id: str = Field(alias="Forlag id")
    isbn_prefix: OptionalStr = Field(default=None, alias="ISBN-prefix")
    land: OptionalStr = Field(default=None, alias="Land")


class Journal(_ChannelBase):
    """One journal (tidsskrift) of DBH table 851."""

    tidsskrift_id: str = Field(alias="Tidsskrift id")
    print_issn: OptionalStr = Field(default=None, alias="Print ISSN")
    online_issn: OptionalStr = Field(default=None, alias="Online ISSN")
    open_access: OptionalStr = Field(default=None, alias="Open Access")
    npi_fagfelt: OptionalStr = Field(default=None, alias="NPI Fagfelt")
    npi_fagomraade: OptionalStr = Field(default=None, alias="NPI Fagområde")
    forlag_id: OptionalStr = Field(default=None, alias="Forlag id")
    etablert_aar: OptionalStr = Field(default=None, alias="Etablert år")
    nedlagt_aar: OptionalStr = Field(default=None, alias="Nedlagt år")
    forlag: OptionalStr = Field(default=None, alias="Forlag")
    utgiver: OptionalStr = Field(default=None, alias="Utgiver")
    utgiverland: OptionalStr = Field(default=None, alias="Utgiverland")
    sprak: OptionalStr = Field(default=None, alias="Språk")
    konferanserapport: OptionalStr = Field(default=None, alias="Konferanserapport")


class _LevelBase(BaseModel):
    """Shared columns of the level-per-year tables 852 and 853.

    A channel that was never assessed for any year comes back as one row
    with empty ``År`` and ``Nivå`` cells; both fields are then ``None``.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    year: Annotated[int | None, BeforeValidator(_blank_to_none)] = Field(
        default=None, alias="År"
    )
    level: OptionalStr = Field(default=None, alias="Nivå")
    internasjonal_tittel: OptionalStr = Field(
        default=None, alias="Internasjonal tittel"
    )


class PublisherLevel(_LevelBase):
    """One publisher-year level row of DBH table 852."""

    forlag_id: str = Field(alias="Forlag id")


class JournalLevel(_LevelBase):
    """One journal-year level row of DBH table 853."""

    tidsskrift_id: str = Field(alias="Tidsskrift id")


__all__ = [
    "Journal",
    "JournalLevel",
    "OptionalStr",
    "Publisher",
    "PublisherLevel",
]
