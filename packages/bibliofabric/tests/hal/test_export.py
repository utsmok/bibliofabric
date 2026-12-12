"""The HAL document adapter against a real search hit."""

import json
from pathlib import Path

from bibliofabric.export.record import as_record
from bibliofabric.hal import HalDocument

FIXTURES = Path(__file__).parent / "fixtures"


def _first_document() -> HalDocument:
    payload = json.loads((FIXTURES / "search_page.json").read_text())
    docs = payload["response"]["docs"]
    return HalDocument.model_validate(docs[0])


def test_document_maps_the_export_record():
    work = _first_document()
    record = as_record(work)
    assert record.title
    assert record.authors
    assert record.source == "hal"
    assert record.source_id == (work.hal_id or work.docid)
    if work.publication_year:
        assert record.year == work.publication_year
    if work.doi:
        assert record.doi == work.doi.lower()
