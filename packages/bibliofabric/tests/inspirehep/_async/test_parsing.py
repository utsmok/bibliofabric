"""Model parsing: real trimmed payloads validate, coercions, envelope fields."""

from bibliofabric.inspirehep import (
    ConferenceRecord,
    LiteratureRecord,
)

from ..conftest import envelope, literature_hit, load_fixture


async def test_literature_record_parses(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("literature.json"))
    record = await client.literature.get(451647)
    assert record.control_number == 451647
    assert record.created is not None and record.created.year == 1997
    assert record.metadata.titles
    assert record.title is not None
    assert record.metadata.arxiv_eprints
    assert record.arxiv_id == record.metadata.arxiv_eprints[0].value


async def test_literature_hit_parses_from_search(client, httpx_mock):
    httpx_mock.add_response(
        json=envelope([literature_hit(4328, citation_count=5000)], total=1)
    )
    page = await client.literature.search(page_size=1)
    record = page.results[0]
    assert record.id == "4328"
    assert record.metadata.citation_count == 5000


async def test_series_number_accepts_int_and_str():
    record = ConferenceRecord.model_validate(
        {
            "id": "1340166",
            "metadata": {
                "control_number": 1340166,
                "series": [{"name": "INTEGRAL", "number": 10}],
            },
        }
    )
    assert record.metadata is not None and record.metadata.series[0].number == 10
    as_text = ConferenceRecord.model_validate(
        {
            "id": "1340166",
            "metadata": {
                "control_number": 1340166,
                "series": [{"name": "INTEGRAL", "number": "10"}],
            },
        }
    )
    assert as_text.metadata is not None and as_text.metadata.series[0].number == "10"


async def test_every_collection_fixture_parses(client, httpx_mock):
    fixtures = {
        "authors": "author.json",
        "institutions": "institution.json",
        "journals": "journal.json",
        "jobs": "job.json",
        "seminars": "seminar.json",
        "conferences": "conference.json",
        "experiments": "experiment.json",
        "data": "data.json",
    }
    for name, fixture in fixtures.items():
        httpx_mock.add_response(json=load_fixture(fixture))
        resource = getattr(client, name)
        record = await resource.get(1)
        assert record.metadata is not None, name
        assert record.control_number is not None, name


async def test_citations_fixture_parses(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("citations.json"))
    page = await client.literature.citations(710805)
    assert page.total == 392
    summary = page.results[0]
    assert summary.title is not None
    assert summary.earliest_date is not None


async def test_extra_keys_stay_accessible():
    record = LiteratureRecord.model_validate(
        {
            "id": "4328",
            "metadata": {
                "control_number": 4328,
                "brand_new_field": {"nested": [1, 2, 3]},
            },
        }
    )
    assert record.metadata is not None
    extra = record.metadata.model_extra
    assert extra is not None
    assert extra["brand_new_field"] == {"nested": [1, 2, 3]}


async def test_safe_coercions():
    record = LiteratureRecord.model_validate(
        {"id": None, "metadata": {"control_number": None, "titles": None, "dois": None}}
    )
    assert record.id is None
    assert record.control_number is None
    metadata = record.metadata
    assert metadata is not None
    assert metadata.titles == []
    assert metadata.dois == []
