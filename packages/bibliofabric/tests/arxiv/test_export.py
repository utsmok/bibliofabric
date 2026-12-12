"""The arXiv entry adapter against a real Atom feed."""

from xml.etree import ElementTree

from bibliofabric.arxiv import ArxivEntry, parse_feed
from bibliofabric.export.record import as_record

from .conftest import load_fixture


def test_entry_maps_the_export_record():
    feed = parse_feed(ElementTree.fromstring(load_fixture("two_entries.xml")))
    entries = feed["entries"]
    entry = next(
        item for item in entries if str(item.get("id", "")).endswith("1706.03762v7")
    )
    work = ArxivEntry.model_validate(entry)
    record = as_record(work)
    assert record.title == "Attention Is All You Need"
    assert record.type == "preprint"
    assert record.year == 2017
    assert record.arxiv_id == "1706.03762"
    assert record.authors
    assert record.source == "arxiv"
    assert record.source_id == "1706.03762"
