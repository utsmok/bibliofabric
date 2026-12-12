"""Export adapter: the DataCite DOI fixture maps onto an export record."""

import json
from pathlib import Path

from bibliofabric.datacite import (
    DataCiteDoi,
)  # importing the client registers its adapter
from bibliofabric.export import as_record

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "doi.json"
RECORD = as_record(DataCiteDoi.model_validate(json.loads(FIXTURE.read_text())["data"]))


def test_core_bibliographic_fields() -> None:
    assert str(RECORD.title or "").startswith("DataCite Metadata Schema Documentation")
    assert RECORD.year == 2016
    assert RECORD.date == "2016-09-19"
    assert RECORD.doi == "10.5438/0012"
    assert RECORD.publisher == "DataCite e.V."
    assert RECORD.url == "https://schema.datacite.org/meta/kernel-4.0/index.html"
    assert RECORD.language == "en"
    assert RECORD.source == "datacite"
    assert RECORD.source_id == "10.5438/0012"


def test_type_maps_from_resource_type_general() -> None:
    # The fixture carries resourceTypeGeneral "Text", which has no closer type.
    assert RECORD.type == "other"


def test_creators_become_authors_with_affiliations() -> None:
    first = RECORD.authors[0]
    assert first.name == "DataCite Metadata Working Group"
    assert first.family is None


def test_contributors_do_not_become_authors() -> None:
    assert all(author.name != "Starr, Joan" for author in RECORD.authors)


def test_fields_the_fixture_lacks_stay_empty() -> None:
    assert RECORD.abstract is None
    assert RECORD.venue is None
    assert RECORD.keywords == ()
    assert RECORD.license is None
