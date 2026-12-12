"""Model tests: both wire shapes, coercions, and the landing pages."""

from bibliofabric.wanfang import WanfangWork, field_value, work_url

from .conftest import load_fixture

LIVE = load_fixture("document_live.json")
WRAPPED = load_fixture("document_wrapped.json")
THESIS = load_fixture("thesis_live.json")


def test_validates_the_live_shape():
    work = WanfangWork.model_validate(LIVE)
    assert work.resource_type == "Periodical"
    assert work.id == "dbch202004054"
    assert work.title == "数字治理与乡村治理的融合路径"
    assert work.creator == ["张三", "李四"]
    assert work.year == 2022
    assert work.venue == "情报杂志"
    assert work.volume == "40"
    assert work.issue == "04"
    assert work.pages == "18-25"
    assert work.doi == "10.3969/j.issn.1002-1965.2022.04.009"
    assert work.issn == "1002-1965"
    assert work.keywords == ["数字治理", "乡村治理"]
    assert work.cited_by_count == 37
    assert work.is_oa is True
    assert work.core_journal == ["CSSCI"]
    assert work.fields["Fund"] == "国家社会科学基金(20BTQ033)"


def test_validates_the_documented_wrappers_shape():
    live = WanfangWork.model_validate(LIVE)
    work = WanfangWork.model_validate(WRAPPED)
    assert work.id == live.id
    assert work.title == live.title
    assert work.creator == live.creator
    assert work.year == live.year
    assert work.cited_by_count == live.cited_by_count
    assert work.fields.keys() == live.fields.keys()


def test_validates_a_thesis_record():
    work = WanfangWork.model_validate(THESIS)
    assert work.resource_type == "Thesis"
    assert work.venue == "武汉大学 硕士"
    assert work.year == 2023
    assert work.cited_by_count == 3


def test_field_value_unwraps_the_protobuf_wrappers():
    assert field_value({"stringValue": "x"}) == "x"
    assert field_value({"numberValue": 3}) == 3
    assert field_value({"boolValue": True}) is True
    assert field_value(
        {"listValue": {"values": [{"stringValue": "a"}, {"stringValue": "b"}]}}
    ) == ["a", "b"]
    assert field_value({"unknown": 1}) is None
    assert field_value("plain") == "plain"


def test_pinyin_author_duplicates_are_dropped():
    work = WanfangWork.model_validate(LIVE)
    assert work.creator == ["张三", "李四"]


def test_authors_fall_back_to_pinyin_when_no_chinese_name_exists():
    work = WanfangWork.model_validate(
        {
            **LIVE,
            "Periodical": {**LIVE["Periodical"], "Creator": ["smith j", "jones k"]},
        }
    )
    assert work.creator == ["smith j", "jones k"]


def test_year_and_citations_of_bad_shapes_stay_none():
    work = WanfangWork.model_validate(
        {
            **LIVE,
            "Periodical": {
                **LIVE["Periodical"],
                "PublishYear": None,
                "CitedCount": "n/a",
            },
        }
    )
    assert work.year is None
    assert work.cited_by_count is None


def test_landing_pages_per_resource_kind():
    assert work_url("Periodical", "dbch202004054") == (
        "https://d.wanfangdata.com.cn/periodical/dbch202004054"
    )
    assert work_url("Thesis", "Y4059419") == (
        "https://d.wanfangdata.com.cn/thesis/Y4059419"
    )
    assert work_url("Conference", "conf123") == (
        "https://d.wanfangdata.com.cn/conference/conf123"
    )
    assert work_url("Standard", "std1") == (
        "https://d.wanfangdata.com.cn/periodical/std1"
    )
    assert WanfangWork.model_validate(LIVE).url == work_url(
        "Periodical", "dbch202004054"
    )
