"""GTR-3 resource tests: paging, filters, records, sub-routes, errors (mocked)."""

import pytest

from bibliofabric import APIError, ConfigurationError, NotFoundError
from bibliofabric.ukrigtr import (
    V3AwardFilters,
    V3OrganisationFilters,
    V3OutcomeFilters,
)

from ..conftest import load_fixture

V3_ORIGIN = "https://gtr.ukri.org"
AWARD_ID = "00011bdd-0971-4c62-a83e-38b0d59c57d5"
PERSON_ID = "0000033a-809e-46c9-82e1-0ea38db915c9"
ORG_ID = "43da475d-8278-4e22-a2e8-98510b81f402"
OUTCOME_ID = "0000103d-6dcb-4486-8072-084713dcda8b"


def v3_body(name: str, **overrides) -> dict:
    """Load a trimmed real v3 payload and override top-level fields."""
    body = load_fixture(name)
    body.update(overrides)
    return body


def v3_paged(name: str, page: int, total_pages: int) -> dict:
    """Load a list fixture whose envelope reports the given paging position.

    Each award's ``grantRefNumber`` carries the page number, so consecutive
    pages differ and the repeated-page guard does not stop the walk.
    """
    body = v3_body(name)
    for item in body["awardList"]:
        award = item["awardListItem"]
        award["grantRefNumber"] = f"{award['grantRefNumber']}-p{page}"
    body["paging"] = {
        "page": page,
        "size": 20,
        "totalPages": total_pages,
        "totalSize": 40,
    }
    return body


async def test_search_sends_json_accept_to_the_v3_origin(httpx_mock, client):
    httpx_mock.add_response(json=v3_body("v3_awards.json"))
    await client.v3.awards.search()
    request = httpx_mock.get_requests()[0]
    assert str(request.url).startswith(f"{V3_ORIGIN}/api/v3/awards?")
    assert sorted(request.url.params.multi_items()) == [("page", "1"), ("size", "20")]
    assert request.headers["accept"] == "application/json"


async def test_search_reads_query_sort_and_paging(httpx_mock, client):
    httpx_mock.add_response(json=v3_body("v3_awards.json"))
    page = await client.v3.awards.search(
        query="water", sort="startDate desc", page=2, page_size=40
    )
    request = httpx_mock.get_requests()[0]
    assert request.url.params["query"] == "water"
    assert request.url.params["sortfield"] == "startDate"
    assert request.url.params["sortorder"] == "D"
    assert request.url.params["page"] == "2"
    assert request.url.params["size"] == "40"
    assert page.total == 193874
    award = page.results[0]
    assert award.project_title.startswith("(Rosie Ram)")
    assert award.lead_org_name == "Royal College of Art"
    assert award.grant_ref_number == "AH/S000712/1"
    assert award.total_grant_value == 4470.0


async def test_sort_directions_map_to_a_and_d(httpx_mock, client):
    httpx_mock.add_response(json=v3_body("v3_awards.json"))
    await client.v3.awards.search(sort="totalGrantValue asc")
    assert httpx_mock.get_requests()[0].url.params["sortorder"] == "A"


async def test_invalid_sort_direction_raises(client):
    with pytest.raises(ConfigurationError):
        await client.v3.awards.search(sort="startDate sideways")


async def test_filters_serialize_as_repeated_parameters(httpx_mock, client):
    httpx_mock.add_response(json=v3_body("v3_awards.json"))
    await client.v3.awards.search(
        filters=V3AwardFilters(
            funder=["BBSRC", "EPSRC"], status=["Active"], year=[2023], person=PERSON_ID
        )
    )
    params = httpx_mock.get_requests()[0].url.params
    assert params.get_list("funder") == ["BBSRC", "EPSRC"]
    assert params.get_list("status") == ["Active"]
    assert params.get_list("year") == ["2023"]
    assert params["person"] == PERSON_ID


async def test_unknown_filter_keys_pass_through_as_parameters(httpx_mock, client):
    filters = V3AwardFilters.model_validate({"brand_new_facet": "bbsrc"})
    httpx_mock.add_response(json=v3_body("v3_awards.json"))
    await client.v3.awards.search(filters=filters)
    assert httpx_mock.get_requests()[0].url.params["brand_new_facet"] == "bbsrc"


async def test_awards_by_person_filter_carry_entity_links(httpx_mock, client):
    httpx_mock.add_response(json=v3_body("v3_awards_byperson.json"))
    page = await client.v3.awards.search(filters=V3AwardFilters(person=PERSON_ID))
    link = page.results[0].entity_link
    assert link is not None
    assert link.link_type == "Person"
    assert link.rel == "TRAINING_GRANT_HOLDER"


async def test_page_size_clamps_to_the_minimum_of_20(httpx_mock, client):
    httpx_mock.add_response(json=v3_body("v3_awards.json"))
    await client.v3.awards.search(page_size=5)
    assert httpx_mock.get_requests()[0].url.params["size"] == "20"


async def test_first_requests_a_page_of_20(httpx_mock, client):
    httpx_mock.add_response(json=v3_body("v3_awards.json"))
    award = await client.v3.awards.first(query="water")
    assert httpx_mock.get_requests()[0].url.params["size"] == "20"
    assert award is not None


async def test_count_reads_paging_total_size(httpx_mock, client):
    httpx_mock.add_response(json=v3_body("v3_awards.json"))
    assert await client.v3.awards.count() == 193874
    assert httpx_mock.get_requests()[0].url.params["size"] == "20"


async def test_iterate_stops_at_total_pages(httpx_mock, client):
    httpx_mock.add_response(json=v3_paged("v3_awards.json", page=1, total_pages=2))
    httpx_mock.add_response(json=v3_paged("v3_awards.json", page=2, total_pages=2))
    httpx_mock.add_response(json=v3_paged("v3_awards.json", page=3, total_pages=2))
    awards = [award async for award in client.v3.awards.iterate(page_size=20)]
    assert len(awards) == 4
    paths = [request.url.params["page"] for request in httpx_mock.get_requests()]
    assert paths == ["1", "2", "3"]


async def test_search_past_total_pages_returns_an_empty_page(httpx_mock, client):
    httpx_mock.add_response(
        json=v3_body(
            "v3_awards.json",
            paging={
                "page": 501,
                "size": 20,
                "totalPages": 500,
                "totalSize": 193874,
            },
        )
    )
    page = await client.v3.awards.search(page=501)
    assert page.results == []


async def test_get_award_merges_the_detail_envelope(httpx_mock, client):
    httpx_mock.add_response(json=v3_body("v3_award_detail.json"))
    award = await client.v3.awards.get(AWARD_ID)
    assert httpx_mock.get_requests()[0].url == f"{V3_ORIGIN}/api/v3/awards/{AWARD_ID}"
    assert award.id == AWARD_ID
    assert award.award_additional_data is not None
    assert award.award_additional_data.scheme == "International Placements"
    assert award.award_additional_data.has_publications is False
    assert award.project_additional_data is not None
    assert award.project_additional_data.abstract_text is not None
    assert award.classifications[0].classification_text == "Fine Art HTP"
    assert award.classifications[0].percentage_funding == 20
    assert award.links[0].organisation is not None
    assert award.links[0].organisation.name == "Royal College of Art"


async def test_get_award_by_grant_reference(httpx_mock, client):
    httpx_mock.add_response(json=v3_body("v3_award_detail.json"))
    award = await client.v3.awards.get("AH/S000712/1", idtype="grantRef")
    request = httpx_mock.get_requests()[0]
    assert request.url.params["idtype"] == "grantRef"
    assert "AH%2FS000712%2F1" in str(request.url)
    assert award.grant_ref_number == "AH/S000712/1"


async def test_foreign_id_type_raises(client):
    with pytest.raises(ConfigurationError):
        await client.v3.persons.get(PERSON_ID, idtype="grantRef")


async def test_award_outcomes_sub_route(httpx_mock, client):
    httpx_mock.add_response(json=v3_body("v3_award_outcomes.json"))
    outcomes = await client.v3.awards.outcomes(
        AWARD_ID, outcome_type=["publication", "keyFinding"]
    )
    request = httpx_mock.get_requests()[0]
    assert request.url.path == f"/api/v3/awards/{AWARD_ID}/outcomes"
    assert request.url.params.get_list("outcometype") == ["publication", "keyFinding"]
    assert outcomes.award is not None
    assert outcomes.award.id == AWARD_ID
    assert isinstance(outcomes.outcome_details, list)


async def test_person_search_and_get(httpx_mock, client):
    httpx_mock.add_response(json=v3_body("v3_persons.json"))
    page = await client.v3.persons.search(query="haworth", sort="surname")
    assert page.results[0].first_name == "Barry"
    assert page.results[0].surname == "Haworth"
    httpx_mock.add_response(json=v3_body("v3_person_detail.json"))
    person = await client.v3.persons.get(PERSON_ID)
    assert httpx_mock.get_requests()[1].url == f"{V3_ORIGIN}/api/v3/persons/{PERSON_ID}"
    assert person.preferred_name == "Barry Haworth"
    assert person.last_published_update_date is not None


async def test_organisation_get_by_ukprn(httpx_mock, client):
    httpx_mock.add_response(json=v3_body("v3_organisation_detail.json"))
    organisation = await client.v3.organisations.get("10007777", idtype="ukprn")
    assert httpx_mock.get_requests()[0].url.params["idtype"] == "ukprn"
    assert organisation.name == "Royal College of Art"
    assert organisation.ext_id is not None
    assert organisation.ext_id.type == "ukprn"
    assert organisation.country == "United Kingdom"
    assert organisation.postcode == "SW7 2EU"
    assert organisation.type == "Academic"


async def test_organisation_region_filter(httpx_mock, client):
    httpx_mock.add_response(json=v3_body("v3_organisations.json"))
    await client.v3.organisations.search(
        filters=V3OrganisationFilters(region=["London", "Scotland"])
    )
    params = httpx_mock.get_requests()[0].url.params
    assert params.get_list("region") == ["London", "Scotland"]


async def test_outcome_search_with_publication_fields(httpx_mock, client):
    httpx_mock.add_response(json=v3_body("v3_outcomes_publications.json"))
    page = await client.v3.outcomes.search(
        filters=V3OutcomeFilters(outcome_type=["publication"], funder=["EPSRC"])
    )
    params = httpx_mock.get_requests()[0].url.params
    assert params.get_list("outcometype") == ["publication"]
    assert params.get_list("funder") == ["EPSRC"]
    publication = page.results[0]
    assert publication.type == "publication"
    assert publication.publication_list_item is not None
    assert publication.publication_list_item.journal == "eLife"
    assert publication.publication_detail is not None
    assert publication.publication_detail.doi == "10.7554/elife.80988"


async def test_outcome_get_merges_the_detail_envelope(httpx_mock, client):
    httpx_mock.add_response(json=v3_body("v3_outcome_detail.json"))
    outcome = await client.v3.outcomes.get(OUTCOME_ID)
    assert (
        httpx_mock.get_requests()[0].url == f"{V3_ORIGIN}/api/v3/outcomes/{OUTCOME_ID}"
    )
    assert outcome.type == "dissemination"
    assert outcome.award is not None
    assert outcome.award.grant_ref_number == "NE/L013223/1"
    assert outcome.award_abstract_text is not None
    assert outcome.outcome_common is not None
    assert outcome.outcome_common.outcome_system == "RF"
    assert outcome.dissemination_detail is not None
    assert outcome.dissemination_detail.form_of_dissemination is not None


async def test_metadata_returns_typed_items(httpx_mock, client):
    httpx_mock.add_response(json=v3_body("v3_gtrmetadata.json"))
    metadata = await client.v3.metadata()
    request = httpx_mock.get_requests()[0]
    assert request.url == f"{V3_ORIGIN}/api/v3/gtrmetadata"
    assert request.headers["accept"] == "application/json"
    item = metadata.items[0]
    assert item.name == "awards.distinctLeadOrganisations"
    assert item.value is not None
    assert item.value.value_integer == 19761


async def test_exists_uses_head_with_the_v3_headers(httpx_mock, client):
    httpx_mock.add_response(status_code=200)
    assert await client.v3.awards.exists(AWARD_ID) is True
    request = httpx_mock.get_requests()[0]
    assert request.method == "HEAD"
    assert request.url == f"{V3_ORIGIN}/api/v3/awards/{AWARD_ID}"
    assert request.headers["accept"] == "application/json"


async def test_exists_is_false_on_head_404(httpx_mock, client):
    httpx_mock.add_response(status_code=404, json=v3_body("v3_error_404.json"))
    assert await client.v3.awards.exists("nope") is False


async def test_unknown_id_raises_not_found(httpx_mock, client):
    httpx_mock.add_response(status_code=404, json=v3_body("v3_error_404.json"))
    with pytest.raises(NotFoundError):
        await client.v3.awards.get("ffffffff-0000-0000-0000-000000000000")


async def test_upstream_400_raises_api_error(httpx_mock, client):
    """A params override can send a size the API rejects with 400."""
    httpx_mock.add_response(status_code=400, json=v3_body("v3_error_400.json"))
    with pytest.raises(APIError):
        await client.v3.awards.search(params={"size": 10})


async def test_batch_get_is_disabled(client):
    with pytest.raises(ConfigurationError):
        await client.v3.persons.batch_get([PERSON_ID])
