"""Model validation against the recorded payloads, both field spellings."""

from datetime import UTC, datetime

from bibliofabric.core import DataProviderStats, Journal, Output, Work
from bibliofabric.core.models import Language, Link, Reference
from bibliofabric.core.unwrapper import CoreUnwrapper

from ..conftest import load_fixture


def test_work_validates_camel_case_payload():
    work = Work.model_validate(load_fixture("work.json"))
    assert work.year_published == 2017
    assert work.doi == "10.48550/arXiv.1706.03762"
    assert work.authors[0].name == "Ashish Vaswani"
    assert work.created_date == datetime(2020, 8, 11, 12, 0, tzinfo=UTC)
    assert work.accepted_date is None  # CORE answers "" for missing dates
    link = work.links[0]
    assert isinstance(link, Link)
    assert link.url is not None and link.url.endswith(".pdf")
    assert work.journals == []
    reference = work.references[0]
    assert isinstance(reference, Reference)
    assert reference.raw is not None
    assert reference.raw.startswith("Sequence to sequence")
    language = work.language
    assert isinstance(language, Language)
    assert language.code == "en"


def test_work_validates_snake_case_spec_spelling():
    work = Work.model_validate(
        {
            "id": 8848131,
            "title": "A work",
            "year_published": 2017,
            "authors": ["Plain String Author"],
            "links": ["https://example.org/a.pdf"],
            "language": "en",
            "journals": ["Example Journal"],
            "accepted_date": "",
            "contributors": [None, "Annotator"],
        }
    )
    assert work.year_published == 2017
    assert work.authors[0].name == "Plain String Author"
    assert work.links[0].url == "https://example.org/a.pdf"
    snake_language = work.language
    assert isinstance(snake_language, Language)
    assert snake_language.code == "en"
    assert work.journals[0].title == "Example Journal"
    assert work.accepted_date is None
    assert work.contributors == ["Annotator"]


def test_output_validates_and_coerces():
    record = Output.model_validate(load_fixture("output.json"))
    assert record.year_published == "2018"
    assert record.document_type == ["research"]
    assert record.deleted is False
    assert record.full_text == "Not available for public API users"
    assert record.repositories[0]["name"] == "Example Repo"


def test_search_envelope_supports_both_total_spellings():
    unwrapper = CoreUnwrapper()
    assert unwrapper.total({"totalHits": "5"}) == 5
    assert unwrapper.total({"total_hits": 7}) == 7
    assert unwrapper.total({}) is None
    assert unwrapper.next_cursor({}) is None
    assert unwrapper.meta({"search_id": "abc", "results": []}) == {"search_id": "abc"}


def test_data_provider_stats_accepts_string_counts():
    stats = DataProviderStats.model_validate(
        load_fixture("data_providers_search.json")["results"][0]["stats"]
    )
    assert stats.count_metadata == "300000"
    assert stats.count_fulltext == "150000"
    assert stats.set_name == "com_1234"
    assert stats.last_seen is not None


def test_journal_model():
    journal = Journal.model_validate(load_fixture("journal.json"))
    assert journal.data_provider_id == 121
    assert journal.identifiers == ["issn:1234-5678"]
