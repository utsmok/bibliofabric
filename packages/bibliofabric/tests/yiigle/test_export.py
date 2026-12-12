"""Export adapter mapping for Yiigle articles."""

from bibliofabric.export.record import ExportRecord, as_record
from bibliofabric.yiigle import YiigleArticle

from .conftest import load_fixture

ARTICLE = load_fixture("article.json")


def as_export(record: dict) -> ExportRecord:
    return as_record(YiigleArticle.model_validate(record))


def test_maps_the_full_record():
    record = as_export(ARTICLE)
    assert record.source == "yiigle"
    assert record.source_id == "1692842"
    assert record.title == "基层医疗卫生机构特色科室建设的策略及思考"
    assert record.type == "article"
    assert record.authors[0].name == "于德华"
    assert record.year == 2026
    assert record.venue == "中华全科医师杂志"
    assert record.volume == "25"
    assert record.issue == "09"
    assert record.first_page == "1037"
    assert record.last_page == "1043"
    assert record.doi == "10.3760/cma.j.cn114798-20260617-00573"
    assert record.cited_by_count is None  # the row's citationNum is 0
    assert record.keywords[0] == "社区卫生服务"
    assert record.url == "https://rs.yiigle.com/cmaid/1692842"
    assert record.extra["doc_type"] == ARTICLE["docType"]
    assert record.extra["oa_mode"] == "开放阅读"


def test_lowercases_the_doi():
    record = as_export({**ARTICLE, "artDoi": "10.3760/CMA.J.2024-001"})
    assert record.doi == "10.3760/cma.j.2024-001"


def test_the_literal_none_string_is_not_an_issn():
    record = as_export({**ARTICLE, "issn": "None"})
    assert record.issns == ()


def test_a_real_issn_survives():
    record = as_export({**ARTICLE, "issn": "1671-4219"})
    assert record.issns == ("1671-4219",)


def test_missing_fields_stay_unset():
    record = as_export(
        {
            **ARTICLE,
            "artDoi": None,
            "artAbstract": None,
            "artificialKeywords": None,
            "citationNum": None,
            "vol": None,
            "issue": None,
            "startPage": None,
            "endPage": None,
            "journalCn": None,
        }
    )
    assert record.doi is None
    assert record.abstract is None
    assert record.keywords == ()
    assert record.cited_by_count is None
    assert record.venue is None
    assert record.volume is None
    assert record.first_page is None


def test_zero_citations_export_as_none_not_zero():
    record = as_export({**ARTICLE, "citationNum": 0})
    assert record.cited_by_count is None


def test_hand_record_round_trips_through_the_dispatch():
    assert as_record(ExportRecord(title="built by hand")) is not None
