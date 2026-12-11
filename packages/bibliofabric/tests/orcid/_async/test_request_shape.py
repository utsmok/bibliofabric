"""Outgoing request shape: paths, Accept headers, paging, guards."""

from urllib.parse import parse_qsl

import pytest
from pydantic import SecretStr

from bibliofabric import ConfigurationError, NotFoundError
from bibliofabric.orcid import OrcidClient

from ..conftest import (
    ORCID_ID,
    expanded_envelope,
    expanded_result,
    load_fixture,
    solr_envelope,
    solr_result,
)

RECORD = load_fixture("record.json")
WORK = load_fixture("work.json")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_params(httpx_mock) -> dict[str, str]:
    return dict(last_request(httpx_mock).url.params)


async def test_record_get_uses_orcid_path_and_accept_json(client, httpx_mock):
    httpx_mock.add_response(json=RECORD)
    record = await client.records.get(f"https://orcid.org/{ORCID_ID}")
    assert record.orcid_identifier.path == ORCID_ID
    request = last_request(httpx_mock)
    assert request.url.path == f"/v3.0/{ORCID_ID}/record"
    assert request.headers["accept"] == "application/json"


async def test_record_exists_uses_get(client, httpx_mock):
    httpx_mock.add_response(json=RECORD)
    assert await client.records.exists(ORCID_ID) is True
    httpx_mock.add_response(status_code=404)
    assert await client.records.exists("0000-0000-0000-0000") is False
    assert [r.method for r in httpx_mock.get_requests()] == ["GET", "GET"]


async def test_record_get_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(status_code=404)
    with pytest.raises(NotFoundError):
        await client.records.get("0000-0000-0000-0000")


async def test_person_sections_hit_their_routes(client, httpx_mock):
    for suffix, method, fixture in [
        ("person", client.person.get, "person.json"),
        ("personal-details", client.person.personal_details, "personal_details.json"),
        ("researcher-urls", client.person.researcher_urls, "researcher_urls.json"),
        ("address", client.person.addresses, "address.json"),
        ("keywords", client.person.keywords, "keywords.json"),
        (
            "external-identifiers",
            client.person.external_identifiers,
            "external_identifiers.json",
        ),
    ]:
        httpx_mock.add_response(json=load_fixture(fixture))
        await method(ORCID_ID)
        assert last_request(httpx_mock).url.path == f"/v3.0/{ORCID_ID}/{suffix}"


@pytest.mark.parametrize(
    ("fetch", "suffix"),
    [
        pytest.param(
            lambda client: client.person.biography,
            "biography",
            id="biography",
        ),
        pytest.param(
            lambda client: client.person.emails,
            "emails",
            id="emails",
        ),
        pytest.param(
            lambda client: client.activities.distinctions,
            "distinctions",
            id="distinctions",
        ),
    ],
)
async def test_missing_sections_return_none(client, httpx_mock, fetch, suffix):
    httpx_mock.add_response(status_code=404)
    section = await fetch(client)(ORCID_ID)
    assert section is None
    assert last_request(httpx_mock).url.path == f"/v3.0/{ORCID_ID}/{suffix}"


async def test_person_not_found_propagates_when_not_empty_404(client, httpx_mock):
    httpx_mock.add_response(status_code=404)
    with pytest.raises(NotFoundError):
        await client.person.get("0000-0000-0000-0000")


async def test_activities_summary(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("activities.json"))
    summary = await client.activities.get(ORCID_ID)
    assert summary.works.put_codes()
    assert last_request(httpx_mock).url.path == f"/v3.0/{ORCID_ID}/activities"


async def test_activities_sections(client, httpx_mock):
    sections = {
        "works": (client.activities.works, "works.json"),
        "educations": (client.activities.educations, "educations.json"),
        "employments": (client.activities.employments, "employments.json"),
        "fundings": (client.activities.fundings, "fundings.json"),
        "peer-reviews": (client.activities.peer_reviews, "peer_reviews.json"),
    }
    for suffix, (method, fixture) in sections.items():
        httpx_mock.add_response(json=load_fixture(fixture))
        section = await method(ORCID_ID)
        assert section is not None
        assert last_request(httpx_mock).url.path == f"/v3.0/{ORCID_ID}/{suffix}"


async def test_single_items_use_singular_routes(client, httpx_mock):
    httpx_mock.add_response(json=WORK)
    work = await client.activities.work(ORCID_ID, 145464015)
    assert work.put_code == 145464015
    assert last_request(httpx_mock).url.path == f"/v3.0/{ORCID_ID}/work/145464015"

    httpx_mock.add_response(json=load_fixture("education.json"))
    education = await client.activities.education(ORCID_ID, 85904)
    assert education.put_code == 85904
    assert last_request(httpx_mock).url.path == f"/v3.0/{ORCID_ID}/education/85904"

    httpx_mock.add_response(json=load_fixture("funding.json"))
    funding = await client.activities.funding(ORCID_ID, 63665)
    assert funding.put_code == 63665
    assert last_request(httpx_mock).url.path == f"/v3.0/{ORCID_ID}/funding/63665"

    httpx_mock.add_response(json=load_fixture("membership.json"))
    membership = await client.activities.affiliation_item(
        ORCID_ID, "membership", 14806385
    )
    assert membership.put_code == 14806385
    assert last_request(httpx_mock).url.path == (
        f"/v3.0/{ORCID_ID}/membership/14806385"
    )


async def test_affiliation_item_rejects_unknown_kind(client):
    with pytest.raises(ConfigurationError, match="kind must be one of"):
        await client.activities.affiliation_item(ORCID_ID, "bogus", 1)


async def test_work_representation_returns_text(client, httpx_mock):
    httpx_mock.add_response(
        content=b"<work:work/>",
        headers={"Content-Type": "application/xml;charset=UTF-8"},
    )
    body = await client.activities.representation(ORCID_ID, "work/145464015")
    assert body == "<work:work/>"
    request = last_request(httpx_mock)
    assert request.headers["accept"] == "application/xml"


async def test_record_representation_returns_text(client, httpx_mock):
    httpx_mock.add_response(content=b"<record/>")
    body = await client.records.representation(ORCID_ID)
    assert body == "<record/>"
    assert last_request(httpx_mock).headers["accept"] == "application/xml"


async def test_expanded_search_sends_q_rows_start(client, httpx_mock):
    httpx_mock.add_response(
        json=expanded_envelope([expanded_result("0000-0002-4189-3154")])
    )
    page = await client.records.expanded_search(
        query="family-name:Kucsko", page_size=2, page=1
    )
    assert page.total == 1
    assert page.page == 1
    assert last_request(httpx_mock).url.path == "/v3.0/expanded-search/"
    assert last_params(httpx_mock) == {
        "q": "family-name:Kucsko",
        "rows": "2",
        "start": "2",
    }


async def test_expanded_search_requires_query(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="requires a non-blank query"):
        await client.records.expanded_search()
    with pytest.raises(ConfigurationError, match="requires a non-blank query"):
        await client.records.expanded_search(query="   ")
    assert not httpx_mock.get_requests()


async def test_solr_search_sends_q_and_reads_results(client, httpx_mock):
    httpx_mock.add_response(json=solr_envelope([solr_result("0000-0002-4189-3154")]))
    page = await client.records.search(query="family-name:Kucsko", page_size=2)
    assert page.total == 1
    assert page.results[0].orcid_id == "0000-0002-4189-3154"
    assert page.results[0].given_names == "Georg"
    assert page.results[0].family_names == "Kucsko"
    assert page.results[0].orcid_identifier.path == "0000-0002-4189-3154"
    assert last_params(httpx_mock) == {
        "q": "family-name:Kucsko",
        "rows": "2",
        "start": "0",
    }


async def test_expanded_search_iterate_stops_at_total(client, httpx_mock):
    first = [expanded_result(f"0000-0002-4189-315{i}") for i in range(2)]
    second = [expanded_result(f"0000-0002-4189-316{i}") for i in range(2)]
    httpx_mock.add_response(json=expanded_envelope(first, num_found=3))
    httpx_mock.add_response(json=expanded_envelope(second, num_found=3))
    records = [
        record
        async for record in client.records.iterate_expanded(
            query="family-name:Kucsko", page_size=2, limit=3
        )
    ]
    assert len(records) == 3
    assert [r.url.params["start"] for r in httpx_mock.get_requests()] == ["0", "2"]


async def test_base_url_override_points_elsewhere(httpx_mock, settings):
    httpx_mock.add_response(json=RECORD)
    client = OrcidClient(settings=settings, base_url="https://orcid.example/v3.0/")
    async with client:
        await client.records.get(ORCID_ID)
    assert last_request(httpx_mock).url.path == f"/v3.0/{ORCID_ID}/record"


async def test_access_token_travels_as_bearer_header(httpx_mock, settings):
    httpx_mock.add_response(json=RECORD)
    held = settings.model_copy(update={"access_token": SecretStr("held-token")})
    async with OrcidClient(settings=held) as client:
        await client.records.get(ORCID_ID)
    assert last_request(httpx_mock).headers["authorization"] == "Bearer held-token"


async def test_client_credentials_mint_one_read_public_token(httpx_mock, settings):
    httpx_mock.add_response(
        url="https://orcid.org/oauth/token",
        method="POST",
        json={
            "access_token": "minted-token",
            "token_type": "bearer",
            "expires_in": 631138518,
            "scope": "/read-public",
        },
    )
    httpx_mock.add_response(json=RECORD, is_reusable=True)
    minting = settings.model_copy(
        update={"client_id": "APP-1", "client_secret": SecretStr("app-secret")}
    )
    async with OrcidClient(settings=minting) as client:
        await client.records.get(ORCID_ID)
        await client.records.get(ORCID_ID)
    token_request, *api_requests = httpx_mock.get_requests()
    form = dict(parse_qsl(token_request.content.decode()))
    assert form["grant_type"] == "client_credentials"
    assert form["client_id"] == "APP-1"
    assert form["scope"] == "/read-public"
    assert len(api_requests) == 2
    assert all(
        r.headers["authorization"] == "Bearer minted-token" for r in api_requests
    )


async def test_blank_orcid_raises_before_any_request(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="non-blank ORCID"):
        await client.records.get("")
    with pytest.raises(ConfigurationError, match="non-blank ORCID"):
        await client.person.biography("   ")
    with pytest.raises(ConfigurationError, match="non-blank ORCID"):
        await client.activities.works_bulk(" ", [1])
    assert not httpx_mock.get_requests()


async def test_record_view_rejects_search_operations(client, httpx_mock):
    with pytest.raises(
        ConfigurationError,
        match="does not support search\\(\\).*Use records.get\\(\\) instead",
    ):
        await client.records._record.search(query="x")
    with pytest.raises(
        ConfigurationError,
        match="does not support iterate\\(\\).*Use client\\.person\\.get\\(\\) instead",
    ):
        client.person.iterate()
    with pytest.raises(
        ConfigurationError,
        match="does not support count\\(\\).*Use client\\.activities\\.get\\(\\) instead",
    ):
        await client.activities.count()
    assert not httpx_mock.get_requests()


async def test_search_views_reject_get_and_exists(client, httpx_mock):
    with pytest.raises(
        ConfigurationError,
        match="does not support get\\(\\).*Use records.expanded_search\\(\\) instead",
    ):
        await client.records._expanded.get(ORCID_ID)
    with pytest.raises(
        ConfigurationError,
        match="does not support exists\\(\\).*Use records.expanded_search\\(\\) instead",
    ):
        await client.records._expanded.exists(ORCID_ID)
    with pytest.raises(
        ConfigurationError,
        match="does not support get\\(\\).*Use records.search\\(\\) instead",
    ):
        await client.records._solr.get(ORCID_ID)
    with pytest.raises(
        ConfigurationError,
        match="does not support exists\\(\\).*Use records.search\\(\\) instead",
    ):
        await client.records._solr.exists(ORCID_ID)
    assert not hasattr(client.records, "batch_get")
    assert not httpx_mock.get_requests()


async def test_search_requires_query_on_iterate_and_count(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="requires a non-blank query"):
        client.records.iterate_expanded()
    with pytest.raises(ConfigurationError, match="requires a non-blank query"):
        client.records.iterate_expanded(query="  ")
    with pytest.raises(ConfigurationError, match="requires a non-blank query"):
        client.records.iterate(query="")
    with pytest.raises(ConfigurationError, match="requires a non-blank query"):
        await client.records.expanded_search()
    with pytest.raises(ConfigurationError, match="requires a non-blank query"):
        await client.records.count(query="   ")
    assert not httpx_mock.get_requests()


async def test_solr_count_sends_query_and_minimal_rows(client, httpx_mock):
    httpx_mock.add_response(json=solr_envelope([], num_found=42))
    assert await client.records.count(query="family-name:hickey") == 42
    assert last_request(httpx_mock).url.path == "/v3.0/search/"
    assert last_params(httpx_mock) == {
        "q": "family-name:hickey",
        "rows": "1",
        "start": "0",
    }


async def test_employment_and_peer_review_single_routes(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("employment.json"))
    employment = await client.activities.employment(ORCID_ID, 85908)
    assert employment.put_code == 85908
    assert last_request(httpx_mock).url.path == f"/v3.0/{ORCID_ID}/employment/85908"

    httpx_mock.add_response(json=load_fixture("peer_review.json"))
    review = await client.activities.peer_review(ORCID_ID, 31091)
    assert review.put_code == 31091
    assert last_request(httpx_mock).url.path == f"/v3.0/{ORCID_ID}/peer-review/31091"


async def test_activities_additional_sections(client, httpx_mock):
    sections = {
        "memberships": client.activities.memberships,
        "invited-positions": client.activities.invited_positions,
        "qualifications": client.activities.qualifications,
        "services": client.activities.services,
    }
    for suffix, method in sections.items():
        httpx_mock.add_response(json={"affiliation-group": []})
        section = await method(ORCID_ID)
        assert section is not None
        assert last_request(httpx_mock).url.path == f"/v3.0/{ORCID_ID}/{suffix}"
    httpx_mock.add_response(status_code=404)
    assert await client.activities.memberships(ORCID_ID) is None
