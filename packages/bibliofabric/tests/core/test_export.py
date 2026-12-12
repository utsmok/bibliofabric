"""The CORE work and output adapters against real payloads."""

from bibliofabric.core import Output, Work
from bibliofabric.export.record import as_record

from .conftest import load_fixture


def test_work_maps_the_export_record():
    work = Work.model_validate(load_fixture("work.json"))
    record = as_record(work)
    assert record.title == "Attention Is All You Need"
    assert record.type == "article"
    assert record.year == 2017
    assert record.doi == "10.48550/arxiv.1706.03762"
    assert len(record.authors) == 2
    assert record.source == "core"
    assert record.source_id


def test_output_maps_the_export_record():
    work = Output.model_validate(load_fixture("output.json"))
    record = as_record(work)
    assert record.title
    assert record.year == 2018
    assert record.source == "core"
