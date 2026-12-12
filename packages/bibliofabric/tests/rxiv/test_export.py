"""The bioRxiv and medRxiv preprint adapter against a real details payload."""

from bibliofabric.export.record import as_record
from bibliofabric.rxiv import Preprint

from .conftest import load_fixture


def test_preprint_maps_the_export_record():
    payload = load_fixture("details_doi.json")
    work = Preprint.model_validate(payload["collection"][0])
    record = as_record(work)
    assert record.title and record.title.startswith("Oxygen restriction induces")
    assert record.type == "preprint"
    assert record.year == 2018
    assert record.date == "2018-06-05"
    assert record.doi == "10.1101/339747"
    assert len(record.authors) == 10
    assert record.source == "rxiv"
    assert record.source_id == "10.1101/339747"
