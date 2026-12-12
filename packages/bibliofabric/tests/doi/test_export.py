"""Export adapter: the CSL JSON fixture maps onto an export record."""

import json
from pathlib import Path

from bibliofabric.doi import CslItem  # importing the client registers its adapter
from bibliofabric.export import as_record

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "cn_datacite_csl.json"
RECORD = as_record(CslItem.model_validate(json.loads(FIXTURE.read_text())))


def test_core_bibliographic_fields() -> None:
    assert RECORD.title == "SJCross/ModularImageAnalysis: Version 0.5.1"
    assert RECORD.type == "software"
    assert RECORD.year == 2018
    assert RECORD.date == "2018-5-1"
    assert RECORD.publisher == "Zenodo"
    assert RECORD.url == "https://zenodo.org/record/1238808"
    assert RECORD.source == "doi"
    assert RECORD.source_id == "10.5281/zenodo.1238808"


def test_the_doi_is_lower_cased_to_its_bare_form() -> None:
    assert RECORD.doi == "10.5281/zenodo.1238808"


def test_authors_keep_the_family_given_split() -> None:
    first = RECORD.authors[0]
    assert first.family == "Cross"
    assert first.given == "Stephen"
    assert first.name == "Stephen Cross"


def test_abstract_comes_from_the_extra_fields() -> None:
    assert RECORD.abstract == "Modular, object-based analysis for ImageJ/Fiji"


def test_fields_the_fixture_lacks_stay_none() -> None:
    assert RECORD.venue is None
    assert RECORD.volume is None
    assert RECORD.issns == ()
