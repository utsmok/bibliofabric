"""The Semantic Scholar paper adapter against a real paper record."""

from bibliofabric.export.record import as_record
from bibliofabric.semanticscholar import Paper

from .conftest import load_fixture


def test_paper_maps_the_export_record():
    work = Paper.model_validate(load_fixture("paper.json"))
    record = as_record(work)
    assert record.title == "Nanometer scale thermometry in a living cell"
    assert record.type == "article"
    assert record.year == 2013
    assert record.doi == "10.1038/nature12373"
    assert record.venue == "Nature"
    assert len(record.authors) == 8
    assert record.source == "semanticscholar"
    assert record.source_id == work.paper_id
