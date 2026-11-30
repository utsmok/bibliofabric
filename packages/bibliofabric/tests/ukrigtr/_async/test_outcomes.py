"""Outcome routes: merged search, typed routes, and the route guards (mocked)."""

import pytest

from bibliofabric import ConfigurationError, NotFoundError
from bibliofabric.ukrigtr import (
    KeyFinding,
    Outcome,
    Publication,
)

from ..conftest import (
    PROJECT_ID,
    envelope,
    key_finding_record,
    outcome_page,
    publication_record,
)


async def test_merged_outcomes_search(httpx_mock, client):
    httpx_mock.add_response(
        json=outcome_page(
            [publication_record()],
            {"keyFinding": [key_finding_record()]},
        )
    )
    page = await client.outcomes.search(page_size=10)
    assert page.total == 2_486_036
    assert [isinstance(record, Outcome) for record in page.results] == [True, True]
    assert page.results[1].model_extra["pubMedId"] == "35171242"
    request = httpx_mock.get_requests()[0]
    assert request.url.params["p"] == "1"
    assert request.url.params["s"] == "10"


async def test_merged_outcomes_meta_drops_the_type_lists(httpx_mock, client):
    httpx_mock.add_response(
        json=outcome_page([publication_record()], {"keyFinding": []})
    )
    page = await client.outcomes.search()
    assert "publication" not in page.meta
    assert "keyFinding" not in page.meta
    assert page.meta["totalPages"] == 24861


async def test_typed_publications_search(httpx_mock, client):
    httpx_mock.add_response(json=envelope("publication", [publication_record()]))
    page = await client.outcomes.publications.search(page_size=20)
    assert isinstance(page.results[0], Publication)
    assert page.results[0].pub_med_id == "35171242"
    path = httpx_mock.get_requests()[0].url.path
    assert path == "/gtr/api/outcomes/publications"


async def test_typed_publications_get(httpx_mock, client):
    record = publication_record()
    httpx_mock.add_response(json=record)
    publication = await client.outcomes.publications.get(record["id"])
    assert isinstance(publication, Publication)
    path = httpx_mock.get_requests()[0].url.path
    assert path == f"/gtr/api/outcomes/publications/{record['id']}"


async def test_typed_key_findings_for_project(httpx_mock, client):
    httpx_mock.add_response(json=envelope("keyFinding", [key_finding_record()]))
    page = await client.outcomes.key_findings.for_project(PROJECT_ID).search()
    assert isinstance(page.results[0], KeyFinding)
    path = httpx_mock.get_requests()[0].url.path
    assert path == f"/gtr/api/projects/{PROJECT_ID}/outcomes/keyfindings"


async def test_further_fundings_read_the_typo_key(httpx_mock, client):
    """The per-type route spells its envelope key "futherfunding" (one r)."""
    httpx_mock.add_response(json=envelope("futherfunding", []))
    page = await client.outcomes.further_fundings.search()
    assert page.results == []


async def test_unrouted_types_raise_on_access(client):
    with pytest.raises(ConfigurationError, match="otherresearchitems"):
        _ = client.outcomes.other_research_items
    with pytest.raises(ConfigurationError, match="exploitations"):
        _ = client.outcomes.exploitations
    with pytest.raises(ConfigurationError, match="researchdatabasesandmodels"):
        _ = client.outcomes.research_databases


async def test_typed_route_404_raises_not_found(httpx_mock, client):
    httpx_mock.add_response(status_code=404, json={"text": "Not Found"})
    with pytest.raises(NotFoundError):
        await client.outcomes.further_fundings.search()


async def test_merged_route_iterate_is_disabled(client):
    """The merged stream repeats records across pages upstream, so iterating
    it would yield mostly duplicates."""
    with pytest.raises(ConfigurationError, match="typed"):
        async for _ in client.outcomes.iterate(limit=2):
            pass


async def test_merged_first_reads_one_search_page(httpx_mock, client):
    """``first()`` works on the merged route without the disabled iterate."""
    records = [publication_record(), key_finding_record()]
    httpx_mock.add_response(json=outcome_page(records[:1], {"keyFinding": records[1:]}))
    first = await client.outcomes.first()
    assert first is not None
    assert first.id in {record["id"] for record in records}
    assert httpx_mock.get_requests()[0].url.params["s"] == "10"


async def test_merged_outcome_records_validate_into_the_base_model(httpx_mock, client):
    """Every outcome type carries the base fields, whatever its type adds."""
    httpx_mock.add_response(
        json=outcome_page(
            [publication_record()],
            {
                "spinOut": [
                    {
                        "id": "SO-1",
                        "outcomeid": "so",
                        "href": None,
                        "links": {"link": []},
                        "ext": None,
                        "created": None,
                        "updated": None,
                        "companyName": "Deep Ltd",
                        "yearEstablished": "2015",
                    },
                ]
            },
        )
    )
    page = await client.outcomes.search()
    spin_out = page.results[1]
    assert isinstance(spin_out, Outcome)
    assert spin_out.title is None
