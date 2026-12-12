"""Record parsing: coercions, optional fields, and extra-key absorption."""

from datetime import datetime

from bibliofabric.opentextbooklibrary import (
    Subject,
    Textbook,
    TextbookContributor,
    TextbookFormat,
    TextbookPublisher,
)

from ..conftest import load_fixture


def test_fixture_record_validates_and_keeps_its_types():
    textbook = Textbook.model_validate(load_fixture("textbook_detail.json")["data"])
    assert textbook.id == 4
    assert textbook.rating == "4" or textbook.rating is None
    assert textbook.updated_at is None or isinstance(textbook.updated_at, datetime)
    assert textbook.copyright_year == 2016
    assert textbook.formats[0].type == "Online"


def test_publisher_year_accepts_int_and_str():
    def publisher(year):
        return TextbookPublisher.model_validate(
            {"id": 1, "name": "Pub", "url": None, "year": year}
        )

    assert publisher(2023).year == "2023"
    assert publisher("2023").year == "2023"
    assert publisher(None).year is None


def test_textbook_reviews_count_is_an_int():
    textbook = Textbook.model_validate({"id": 4, "textbook_reviews_count": 7})
    assert textbook.textbook_reviews_count == 7


def test_contributor_carries_the_undocumented_title_field():
    contributor = TextbookContributor.model_validate(
        {
            "id": 1,
            "contribution": "Author",
            "primary": True,
            "corporate": True,
            "title": None,
            "first_name": "Portland Community College",
            "last_name": "Faculty",
        }
    )
    assert contributor.corporate is True
    assert contributor.first_name == "Portland Community College"


def test_format_type_is_the_wire_name_not_the_spec_name():
    format = TextbookFormat.model_validate(
        {
            "id": 1645,
            "type": "PDF",
            "url": "https://example.org/book.pdf",
            "price": {"cents": 0, "currency_iso": "USD"},
            "isbn": None,
        }
    )
    assert format.type == "PDF"
    assert format.price is not None and format.price.cents == 0


def test_extra_keys_are_absorbed():
    textbook = Textbook.model_validate(
        {"id": 4, "title": "T", "brand_new_upstream_field": [1, 2]}
    )
    assert textbook.model_extra == {"brand_new_upstream_field": [1, 2]}


def test_null_fields_stay_none_and_lists_default_empty():
    textbook = Textbook.model_validate({"id": 4, "isbn10": None, "isbn13": None})
    assert textbook.isbn10 is None
    assert textbook.contributors == []
    assert textbook.subjects == []


def test_subject_children_nest():
    subject = Subject.model_validate(
        {
            "id": 2,
            "name": "Business",
            "call_number": "HF5001",
            "textbooks_count": 144,
            "child_subjects": [
                {"id": 18, "name": "Accounting", "call_number": "HF5625"}
            ],
            "url": "https://open.umn.edu/opentextbooks/subjects/2",
        }
    )
    assert subject.child_subjects[0].name == "Accounting"
    assert subject.child_subjects[0].child_subjects == []
