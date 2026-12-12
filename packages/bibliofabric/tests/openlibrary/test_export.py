"""The Open Library work and edition adapters against real records."""

from bibliofabric.export.record import as_record
from bibliofabric.openlibrary import Edition, Work

from .conftest import load_fixture


def test_work_maps_the_export_record():
    work = Work.model_validate(load_fixture("work.json"))
    record = as_record(work)
    assert record.title == "Fantastic Mr Fox"
    assert record.type == "book"
    assert len(record.authors) == 1
    assert record.keywords
    assert record.source == "openlibrary"
    assert record.source_id == "OL45804W"


def test_edition_maps_the_export_record():
    work = Edition.model_validate(load_fixture("edition.json"))
    record = as_record(work)
    assert record.title == "The Hobbit"
    assert record.type == "book"
    assert record.year == 2009
    assert record.publisher == "HarperCollins"
    assert "0261102214" in record.isbns
    assert record.source == "openlibrary"
    assert record.source_id == "OL37509862M"
