"""Export adapter mapping for Wanfang records."""

from bibliofabric.export.record import ExportRecord, as_record
from bibliofabric.wanfang import WanfangWork

from .conftest import load_fixture

LIVE = load_fixture("document_live.json")
THESIS = load_fixture("thesis_live.json")


def as_export(record: dict) -> ExportRecord:
    return as_record(WanfangWork.model_validate(record))


def test_maps_the_full_record():
    record = as_export(LIVE)
    assert record.source == "wanfang"
    assert record.source_id == "dbch202004054"
    assert record.title == "数字治理与乡村治理的融合路径"
    assert record.type == "article"
    assert [author.name for author in record.authors] == ["张三", "李四"]
    assert record.year == 2022
    assert record.venue == "情报杂志"
    assert record.volume == "40"
    assert record.issue == "04"
    assert record.first_page == "18"
    assert record.last_page == "25"
    assert record.doi == "10.3969/j.issn.1002-1965.2022.04.009"
    assert record.issns == ("1002-1965",)
    assert record.keywords == ("数字治理", "乡村治理")
    assert record.cited_by_count == 37
    assert record.url == "https://d.wanfangdata.com.cn/periodical/dbch202004054"
    assert record.extra["fund"] == "国家社会科学基金(20BTQ033)"
    assert record.extra["is_oa"] is True


def test_maps_a_thesis_record():
    record = as_export(THESIS)
    assert record.type == "thesis"
    assert record.venue == "武汉大学 硕士"
    assert record.first_page is None  # a single page number is not a span
    assert record.extra["pages"] == "65"


def test_maps_a_conference_record():
    record = as_export({**LIVE, "resourceType": "Conference"})
    assert record.type == "conference-paper"


def test_an_unknown_resource_type_maps_to_other():
    doc = {
        "resourceType": "Standard",
        "Standard": {"Id": "std1", "Type": "Standard", "Title": ["信息安全技术"]},
        "fields": {},
    }
    record = as_export(doc)
    assert record.type == "other"
    assert record.source_id == "std1"
    assert record.url == "https://d.wanfangdata.com.cn/periodical/std1"


def test_lowercases_the_doi():
    record = as_export(
        {**LIVE, "Periodical": {**LIVE["Periodical"], "DOI": "10.3969/ABC"}}
    )
    assert record.doi == "10.3969/abc"


def test_missing_fields_stay_unset():
    bare = {
        "resourceType": "Periodical",
        "Periodical": {"Id": "x1", "Title": ["t"]},
        "fields": {},
    }
    record = as_export(bare)
    assert record.doi is None
    assert record.year is None
    assert record.authors == ()
    assert record.issns == ()
    assert record.cited_by_count is None
    assert record.extra == {"resource_type": "Periodical"}


def test_hand_record_round_trips_through_the_dispatch():
    assert as_record(ExportRecord(title="built by hand")) is not None
