"""Model validation against trimmed real payloads."""

import pytest
from pydantic import ValidationError as PydanticValidationError

from bibliofabric.exceptions import ConfigurationError
from bibliofabric.openlibrary import (
    Author,
    Edition,
    Subject,
    Work,
    normalize_olid,
    normalize_subject_slug,
)

from .conftest import load_fixture


def test_work_record_and_search_document_validate():
    record = Work.model_validate(load_fixture("work.json"))
    assert record.title == "Fantastic Mr Fox"
    assert record.description and record.description.startswith("The main character")
    assert record.authors[0].author is not None
    assert record.authors[0].author.key == "/authors/OL34184A"
    assert record.subjects and record.covers

    search_document = Work.model_validate(
        {
            "key": "/works/OL27448W",
            "title": "The Hobbit",
            "author_key": ["OL34184A"],
            "first_publish_year": 1937,
            "edition_count": 231,
            "ebook_access": "borrowable",
            "type": "work",
        }
    )
    assert search_document.first_publish_year == 1937
    assert search_document.author_key == ["OL34184A"]
    assert search_document.type is not None
    assert search_document.type.key == "work"


def test_edition_record_coercions():
    edition = Edition.model_validate(load_fixture("edition.json"))
    assert edition.publishers == ["HarperCollins"]
    assert edition.isbn_13 and edition.languages == ["/languages/eng"]
    assert edition.first_sentence == "This is a story of long ago."


def test_author_record_and_search_document_validate():
    author = Author.model_validate(load_fixture("author.json"))
    assert author.name == "Ursula K. Le Guin"
    assert author.remote_ids.get("wikidata") == "Q181659"
    assert author.bio and "1929" in author.bio
    assert author.photos

    search_document = Author.model_validate(
        {
            "key": "/authors/OL31353A",
            "name": "Ursula K. Le Guin",
            "type": "author",
            "top_work": "A Wizard of Earthsea",
            "work_count": 253,
            "ratings_average": 4.1,
        }
    )
    assert search_document.type is not None
    assert search_document.type.key == "author"
    assert search_document.ratings_average == 4.1


def test_subject_page_validates():
    subject = Subject.model_validate(load_fixture("subject.json"))
    assert subject.work_count == 19009
    assert subject.works
    assert subject.works[0].authors or subject.works[0].cover_id


def test_subject_page_is_empty_for_unknown_names():
    subject = Subject.model_validate(load_fixture("subject_empty.json"))
    assert subject.works == []


def test_bad_payload_rejects_the_record():
    payload = {"title": ["Fantastic Mr Fox"], "covers": "not-a-list", "key": 45}
    with pytest.raises(PydanticValidationError):
        Work.model_validate(payload)


def test_normalize_olid_accepts_three_spellings():
    assert normalize_olid("OL45804W") == "OL45804W"
    assert normalize_olid("/works/OL45804W") == "OL45804W"
    assert normalize_olid("https://openlibrary.org/works/OL45804W") == "OL45804W"
    assert normalize_olid("/authors/OL31353A") == "OL31353A"
    with pytest.raises(ConfigurationError):
        normalize_olid("not-an-olid")


def test_normalize_subject_slug():
    assert normalize_subject_slug("Love") == "love"
    assert normalize_subject_slug(" science fiction ") == "science_fiction"
    assert normalize_subject_slug("/subjects/love.json") == "love"
    assert normalize_subject_slug("https://openlibrary.org/subjects/love") == "love"
