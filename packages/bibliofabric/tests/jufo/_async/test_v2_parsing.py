"""Typed models against trimmed real v2 payloads."""

from datetime import date

import pytest
from pydantic import ValidationError

from bibliofabric.jufo import (
    IdentifiedObject,
    V2Channel,
    V2SearchFilters,
)

from ..conftest import load_fixture

SERIES = load_fixture("v2_channel_series.json")
PUBLISHER = load_fixture("v2_channel_publisher.json")
CONFERENCE = load_fixture("v2_channel_conference.json")
HITS_NAME = load_fixture("v2_hits_name.json")


def test_series_record_fields():
    record = V2Channel.model_validate(SERIES)
    assert record.jufo_id == 89817
    assert record.title == "Naturen"
    assert record.level == 0
    assert record.issn_print == "0028-0887"
    assert record.type is not None and record.type.id == "Series"
    assert record.country is not None
    assert record.country.localized_labels["fi"] == "Norja"
    assert record.level_history[2026] == 0
    assert record.level_history[2015] is None
    assert len(record.level_history) == 15
    assert record.created is not None and record.created.year == 2021
    assert record.isbn_prefixes is None


def test_series_external_block():
    record = V2Channel.model_validate(SERIES)
    external = record.external
    assert external is not None
    assert external.index_info == ["Open policy finder", "Openalex"]
    assert external.level_norway == 0
    assert external.license is not None
    assert external.license.sa_published == "CC BY"
    assert external.oa_info is not None
    assert external.oa_info.is_sa is True
    assert external.oa_info.is_oa is False
    assert external.oa_info.is_diamond_oa is False
    assert external.other_disciplines == {"norway": ["Biosciences"]}
    assert external.volume == -1


def test_publisher_record_splits_the_isbn_string():
    """The v2.0 routes serve ISBN roots as one semicolon-joined string."""
    record = V2Channel.model_validate(PUBLISHER)
    assert record.jufo_id == 5000
    assert record.isbn_prefixes == ["978-3-7720", "978-3-8233"]
    assert record.type is not None and record.type.id == "Book publisher"


def test_conference_record_nulls_and_abbreviation():
    record = V2Channel.model_validate(CONFERENCE)
    assert record.abbreviation == "GRAPP"
    assert record.country is None
    assert record.year_start is None
    assert record.publisher_name is None
    assert record.language_iso639_2 is None
    assert record.external is not None
    assert record.external.oa_info is not None
    assert record.external.oa_info.has_apc is None
    assert record.external.other_disciplines == {"norway": None}
    assert record.external.volume is None


def test_empty_list_country_maps_to_none():
    """The upstream change log lists an empty list as an absent value."""
    row = dict(CONFERENCE)
    assert isinstance(row, dict)
    row["country"] = []
    assert V2Channel.model_validate(row).country is None


def test_search_hits_are_full_records():
    records = [V2Channel.model_validate(row) for row in HITS_NAME]
    assert all(isinstance(record, V2Channel) for record in records)
    assert records[0].country is not None
    assert records[0].country.id == "GB"


def test_isbn_list_wire_form():
    """The v2.1 change log describes ISBN roots as a JSON array."""
    row = dict(PUBLISHER)
    assert isinstance(row, dict)
    row["isbn"] = ["978-81-322", "978-3-540"]
    assert V2Channel.model_validate(row).isbn_prefixes == [
        "978-81-322",
        "978-3-540",
    ]


def test_unknown_wire_key_is_ignored():
    row = dict(SERIES)
    assert isinstance(row, dict)
    row["some_future_field"] = "value"
    record = V2Channel.model_validate(row)
    assert record.jufo_id == 89817


def test_filter_model_serializes_aliases():
    filters = V2SearchFilters(
        name="nature",
        isbn_prefix="978-3-540",
        abbreviation="GRAPP",
        channel_type="series",
        min_modified="2020-01-01",
        max_modified="2026-06-30",
    )
    dumped = filters.model_dump(exclude_none=True, by_alias=True)
    assert dumped == {
        "name": "nature",
        "isbn": "978-3-540",
        "abbr": "GRAPP",
        "type": "series",
        "min_modified": date(2020, 1, 1),
        "max_modified": date(2026, 6, 30),
    }


def test_filter_model_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        V2SearchFilters(nimi="nature")


def test_identified_object_labels():
    assert isinstance(SERIES, dict)
    country_record = SERIES["country"]
    assert isinstance(country_record, dict)
    country = IdentifiedObject.model_validate(country_record)
    assert country.id == "NO"
    assert country.localized_labels == {
        "en": "Norway",
        "fi": "Norja",
        "sv": "Norge",
    }
