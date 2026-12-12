"""The INSPIRE-HEP literature adapter against a real literature record."""

from bibliofabric.export.record import as_record
from bibliofabric.inspirehep import LiteratureRecord

from .conftest import load_fixture


def test_literature_maps_the_export_record():
    work = LiteratureRecord.model_validate(load_fixture("literature.json"))
    record = as_record(work)
    assert record.title and record.title.startswith("The Large $N$ limit")
    assert record.type == "article"
    assert record.doi == "10.4310/atmp.1998.v2.n2.a1"
    assert record.authors[0].name == "Maldacena, Juan Martin"
    assert record.source == "inspirehep"
    assert record.source_id == "451647"
