"""The export adapter: Open Textbook Library textbooks as source-neutral records."""

from bibliofabric.export import ExportAuthor, ExportRecord, as_record
from bibliofabric.opentextbooklibrary import Textbook

from ..conftest import load_fixture


def detail_record() -> Textbook:
    return Textbook.model_validate(load_fixture("textbook_detail.json")["data"])


def test_adapter_is_registered_for_textbooks():
    record = as_record(detail_record())
    assert isinstance(record, ExportRecord)


def test_record_carries_the_book_fields():
    record = as_record(detail_record())
    assert record.type == "book"
    assert record.title == "Accounting in the Finance World"
    assert record.year == 2016
    assert record.date == "2016"
    assert record.publisher == "University of Minnesota Libraries Publishing"
    assert (
        record.url
        == "https://open.umn.edu/opentextbooks/textbooks/financial-accounting"
    )
    assert record.doi is None
    assert record.isbns == ("9781946135100",)
    assert record.license == "Attribution-NonCommercial-ShareAlike"
    assert record.language == "eng"
    assert record.source == "opentextbooklibrary"
    assert record.source_id == "4"


def test_authors_are_only_credited_authors():
    textbook = Textbook.model_validate(
        {
            "id": 9,
            "title": "T",
            "contributors": [
                {
                    "id": 1,
                    "contribution": "Author",
                    "first_name": "Barbara",
                    "last_name": "Illowsky",
                },
                {
                    "id": 2,
                    "contribution": "Editor",
                    "first_name": "Ed",
                    "last_name": "Ito",
                },
            ],
        }
    )
    record = as_record(textbook)
    assert record.authors == (
        ExportAuthor(name="Barbara Illowsky", given="Barbara", family="Illowsky"),
    )


def test_subject_names_become_keywords_and_formats_stay_in_extra():
    record = as_record(detail_record())
    assert "Accounting" in record.keywords
    assert record.extra["rating"] is None or isinstance(record.extra["rating"], str)
    assert isinstance(record.extra["formats"], list)


def test_minimal_record_exports_with_defaults():
    record = as_record(Textbook.model_validate({"id": 7, "title": "Only a title"}))
    assert record.type == "book"
    assert record.authors == ()
    assert record.year is None
    assert record.date is None
    assert record.publisher is None
    assert record.isbns == ()
    assert record.source_id == "7"
