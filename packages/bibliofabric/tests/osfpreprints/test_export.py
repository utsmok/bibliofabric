"""The OSF preprint and citation adapters against real payloads."""

from bibliofabric.export.record import as_record
from bibliofabric.osfpreprints import OsfCitation, OsfPreprint

from .conftest import load_fixture


def test_preprint_maps_the_export_record():
    work = OsfPreprint.model_validate(load_fixture("preprint"))
    record = as_record(work)
    assert record.title and record.title.startswith("Free recall is sculpted")
    assert record.type == "preprint"
    assert record.year == 2026
    assert record.keywords
    assert record.source == "osfpreprints"
    assert record.source_id == work.id


def test_citation_maps_the_export_record():
    work = OsfCitation.model_validate(load_fixture("citation"))
    record = as_record(work)
    assert record.title
    assert record.authors[0].family == "Zhang"
    assert record.publisher
    assert record.extra["citation_type"] == work.citation_type
    assert record.source == "osfpreprints"
