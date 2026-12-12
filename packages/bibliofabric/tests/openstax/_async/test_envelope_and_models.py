"""Envelope reading, models against real payloads, and the export adapter."""

import pytest

from bibliofabric import APIError
from bibliofabric.export.record import as_record
from bibliofabric.openstax import Book
from bibliofabric.openstax.unwrapper import OpenStaxUnwrapper

from ..conftest import book_detail, books_page, load_fixture


def test_results_reads_the_items_envelope():
    records = OpenStaxUnwrapper().results(books_page())
    assert [record["meta"]["slug"] for record in records] == [
        "additive-manufacturing-essentials",
        "cálculo-volumen-1",
    ]


def test_results_raises_on_the_message_error_shape():
    body = load_fixture("message_error.json")
    with pytest.raises(APIError, match="type doesn't exist"):
        OpenStaxUnwrapper().results(body)


def test_total_reads_meta_total_count():
    assert OpenStaxUnwrapper().total(books_page()) == 130
    assert OpenStaxUnwrapper().total({"meta": {}}) is None


def test_item_returns_the_page_itself():
    assert OpenStaxUnwrapper().item(book_detail())["id"] == 873


def test_book_model_reads_the_streamfield_shapes():
    book = Book.model_validate(book_detail())
    assert book.title == "Additive Manufacturing Essentials"
    assert book.author_names[0] == "John E. Barnes"
    assert book.slug_value == "additive-manufacturing-essentials"
    assert book.locale_value == "en"
    assert [subject.subject_name for subject in book.book_subjects] == [
        "Science",
        "Business",
    ]
    assert book.book_subjects[0].subject_name == "Science"
    assert book.digital_isbn_13 == "978-1-961584-65-5"
    assert (book.license_name or "").startswith("Creative Commons Attribution")
    assert book.license_version == "4.0"
    assert book.adoptions is None or isinstance(book.adoptions, int)


def test_book_model_allows_undocumented_fields():
    book = Book.model_validate({"id": 1, "brand_new_field": {"a": 1}})
    assert book.id == 1


def test_selected_listing_validates_into_the_book_model():
    page = books_page()
    slim = {
        "id": page["items"][0]["id"],
        "meta": page["items"][0]["meta"],
        "title": page["items"][0]["title"],
    }
    book = Book.model_validate(slim)
    assert book.slug_value == "additive-manufacturing-essentials"
    assert book.author_names == ()


def test_export_adapter_maps_the_book_record():
    record = as_record(Book.model_validate(book_detail()))
    assert record.title == "Additive Manufacturing Essentials"
    assert record.type == "book"
    assert [author.name for author in record.authors][:2] == [
        "John E. Barnes",
        "Timothy E. Simpson, Ph.D.",
    ]
    assert record.publisher == "OpenStax"
    assert record.year == 2025
    assert record.date == "2025-03-05"
    assert record.doi is None
    assert "9781961584655" in record.isbns
    assert (
        record.license
        == "Creative Commons Attribution-NonCommercial-ShareAlike License"
    )
    assert record.keywords == ("Science", "Business")
    assert record.language == "en"
    assert record.source == "openstax"
    assert record.source_id == "additive-manufacturing-essentials"
    assert record.extra["license_version"] == "4.0"
    assert (
        record.url
        == "https://openstax.org/details/books/additive-manufacturing-essentials"
    )


def test_export_adapter_maps_the_spanish_listing_record():
    es_book = books_page()["items"][1]
    record = as_record(Book.model_validate(es_book))
    assert record.language == "es"
    assert record.year == 2022
    assert (
        tuple(author.name for author in record.authors)
        == Book.model_validate(es_book).author_names
    )
