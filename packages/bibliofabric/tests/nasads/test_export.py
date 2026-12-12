"""The NASA ADS doc adapter against a real search page."""

from bibliofabric.export.record import as_record
from bibliofabric.nasads import Doc

from .conftest import load_fixture


def test_doc_maps_the_export_record():
    payload = load_fixture("search_page.json")
    work = Doc.model_validate(payload["response"]["docs"][0])
    record = as_record(work)
    assert record.title and record.title.startswith("X-ray properties")
    assert record.type == "article"
    assert record.year == 2012
    assert record.doi == "10.1051/0004-6361/201118723"
    assert record.authors[0].name == "Ranalli, P."
    assert record.source == "nasads"
    assert record.source_id == "2012A&A...542A..16R"
