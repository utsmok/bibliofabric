"""The Zenodo record adapter against a real publication record."""

from bibliofabric.export.record import as_record
from bibliofabric.zenodo import ZenodoRecord

from .conftest import load_fixture


def test_record_publication_maps_the_export_record():
    work = ZenodoRecord.model_validate(load_fixture("record_publication.json"))
    record = as_record(work)
    assert record.title and record.title.startswith("Open Education")
    assert record.type == "article"
    assert record.year == 2026
    assert record.date == "2026-11-26"
    assert record.doi == "10.5281/zenodo.24562933"
    assert record.authors[0].name == "European Network of Open Education Librarians"
    assert record.language == "eng"
    assert record.license == "cc-by-4.0"
    assert record.source == "zenodo"
    assert record.source_id == str(work.id)
