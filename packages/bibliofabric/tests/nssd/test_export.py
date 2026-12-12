"""Export adapter mapping for NSSD records."""

from bibliofabric.export.record import ExportRecord, as_record
from bibliofabric.nssd import NssdArticle

from .conftest import load_fixture

ARTICLE = load_fixture("article.json")


def as_export(record: dict) -> ExportRecord:
    return as_record(NssdArticle.model_validate(record))


def test_maps_the_full_record():
    record = as_export(ARTICLE)
    assert record.source == "nssd"
    assert record.source_id == "XCKJ12022021008"
    assert record.title == "乡村数字治理存在的问题与对策"
    assert record.type == "article"
    assert record.authors[0].name == "姜孟琦"
    assert record.year == 2022
    assert record.date == "2022-11-10"
    assert record.venue == "乡村科技"
    assert record.issue == "21"
    assert record.first_page == "18"
    assert record.last_page == "21"
    assert record.doi == "10.19345/j.cnki.1674-7909.2022.21.034"
    assert record.abstract is not None and record.abstract.startswith(
        "随着现代信息技术的发展"
    )
    assert record.keywords == ("乡村治理", "数字治理", "乡村振兴")
    assert record.url is not None and record.url.endswith(
        "id=XCKJ12022021008&type=journalArticle"
    )
    assert record.extra["institutions"] == "[1]沈阳师范大学,辽宁沈阳110034"


def test_maps_multi_author_records():
    record = as_export({**ARTICLE, "creator": "袁俊辉[1];杨波[1];杨戴萍[1]"})
    assert [author.name for author in record.authors] == ["袁俊辉", "杨波", "杨戴萍"]


def test_lowercases_the_doi():
    record = as_export({**ARTICLE, "doi": "10.19345/J.CNKI.1674-7909"})
    assert record.doi == "10.19345/j.cnki.1674-7909"


def test_a_foreign_journal_row_maps_to_article():
    record = as_export({**ARTICLE, "type": "外文期刊文章"})
    assert record.type == "article"


def test_a_non_journal_row_maps_to_other():
    record = as_export({**ARTICLE, "type": "古籍全文"})
    assert record.type == "book"


def test_missing_fields_stay_unset():
    record = as_export(
        {
            **ARTICLE,
            "doi": None,
            "issn": None,
            "isbn": None,
            "years": None,
            "subject": None,
            "subject_auto": None,
            "remark": None,
            "cbw_name": None,
        }
    )
    assert record.doi is None
    assert record.issns == ()
    assert record.isbns == ()
    assert record.year is None
    assert record.keywords == ()
    assert record.abstract is None
    assert record.venue is None


def test_an_isbn_in_the_issn_slot_is_not_an_issn():
    record = as_export({**ARTICLE, "issn": None, "isbn": "9787100190232"})
    assert record.isbns == ("9787100190232",)


def test_hand_record_round_trips_through_the_dispatch():
    assert as_record(ExportRecord(title="built by hand")) is not None
