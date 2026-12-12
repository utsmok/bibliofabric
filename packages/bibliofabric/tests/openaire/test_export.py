"""The OpenAIRE research product adapter against a real product record."""

import json
from pathlib import Path

from bibliofabric.export.record import as_record
from bibliofabric.openaire import ResearchProduct

FIXTURES = Path(__file__).parent / "fixtures"


def test_research_product_maps_the_export_record():
    work = ResearchProduct.model_validate(
        json.loads((FIXTURES / "rp_by_id.json").read_text())
    )
    record = as_record(work)
    assert record.title and record.title.startswith("The fundamental structures")
    assert record.type == "article"
    assert record.year == 2026
    assert len(record.authors) == 1
    assert record.source == "openaire"
    assert record.source_id == work.id
