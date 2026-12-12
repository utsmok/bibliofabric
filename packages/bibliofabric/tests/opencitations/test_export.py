"""The OpenCitations Meta record adapter against a real metadata row."""

from bibliofabric.export.record import as_record
from bibliofabric.opencitations import MetadataRecord

from .conftest import load_fixture_json


def test_metadata_row_maps_the_export_record():
    work = MetadataRecord.model_validate(load_fixture_json("metadata_single.json")[0])
    record = as_record(work)
    assert record.title and record.title.startswith("Setting Our Bibliographic")
    assert record.year
    assert record.doi == "10.1108/jd-12-2013-0166"
    assert record.authors[0].family == "Peroni"
    assert record.authors[0].given == "Silvio"
    assert record.authors[0].orcid == "0000-0003-0530-4305"
    assert record.source == "opencitations"
    assert record.source_id == "br/06180334099"
