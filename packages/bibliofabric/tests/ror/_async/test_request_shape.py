"""Outgoing request shape: paths, params, filter syntax, paging, guards."""

import logging

import httpx
import pytest

from bibliofabric import APIError, ConfigurationError, NotFoundError
from bibliofabric.ror import OrganizationFilters, RorClient, RorSettings

from ..conftest import envelope, load_fixture, organization

ORGANIZATION = load_fixture("organization.json")
PAGE = load_fixture("search_page.json")
ERRORS_FILTER = load_fixture("errors_filter.json")
ERRORS_PAGE = load_fixture("errors_page.json")
NOT_FOUND = load_fixture("notfound.json")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_params(httpx_mock) -> dict[str, str]:
    return dict(last_request(httpx_mock).url.params)


async def test_get_uses_bare_ror_id_and_accepts_json(client, httpx_mock):
    httpx_mock.add_response(json=ORGANIZATION)
    record = await client.organizations.get("https://ror.org/006HF6230")
    assert record.id == ORGANIZATION["id"]
    request = last_request(httpx_mock)
    assert request.url.path == "/v2/organizations/006hf6230"
    assert request.headers["accept"] == "application/json"


@pytest.mark.parametrize(
    "id", ["006hf6230", "https://ror.org/006hf6230", "ror.org/006hf6230"]
)
async def test_get_accepts_the_three_id_forms_of_ror(client, httpx_mock, id):
    """ROR documents the bare id, the record URL, and ``ror.org/<id>`` as valid."""
    httpx_mock.add_response(json=ORGANIZATION)
    await client.organizations.get(id)
    assert last_request(httpx_mock).url.path == "/v2/organizations/006hf6230"


async def test_get_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(json=NOT_FOUND, status_code=404)
    with pytest.raises(NotFoundError) as error:
        await client.organizations.get("00yjdzt39")
    assert "does not exist" in str(error.value)


async def test_exists_uses_get(client, httpx_mock):
    httpx_mock.add_response(json=ORGANIZATION)
    assert await client.organizations.exists("006hf6230") is True
    httpx_mock.add_response(json=NOT_FOUND, status_code=404)
    assert await client.organizations.exists("00yjdzt39") is False
    assert [r.method for r in httpx_mock.get_requests()] == ["GET", "GET"]


async def test_search_sends_mapping_filters_and_options(client, httpx_mock):
    httpx_mock.add_response(json=PAGE)
    page = await client.organizations.search(
        {"types": ["education", "nonprofit"], "country.country_code": "NL"},
        advanced="established:[1900 TO 2000]",
        all_status=True,
        page=3,
    )
    assert page.total == PAGE["number_of_results"]
    assert page.page == 3
    assert last_request(httpx_mock).url.path == "/v2/organizations"
    assert last_params(httpx_mock) == {
        "filter": "types:education,types:nonprofit,country.country_code:NL",
        "page": "3",
        "query.advanced": "established:[1900 TO 2000]",
        "all_status": "true",
    }


async def test_search_sends_filter_model_with_aliases(client, httpx_mock):
    httpx_mock.add_response(json=PAGE)
    await client.organizations.search(
        OrganizationFilters(status="inactive", country_code="NL")
    )
    assert last_params(httpx_mock) == {
        "filter": "status:inactive,country.country_code:NL",
        "page": "1",
    }


async def test_search_omits_empty_filters(client, httpx_mock):
    httpx_mock.add_response(json=PAGE)
    await client.organizations.search(None)
    assert last_params(httpx_mock) == {"page": "1"}


@pytest.mark.parametrize(
    ("kwargs", "fragment"),
    [
        ({"sort": "name"}, "does not support sorting"),
        ({"select": ["id"]}, "does not support field selection"),
        ({"cursor": "*"}, "does not support cursor paging"),
        ({"page_size": 50}, "does not support a page size"),
    ],
)
async def test_unsupported_options_raise_without_request(
    client, httpx_mock, kwargs, fragment
):
    with pytest.raises(ConfigurationError, match=fragment):
        await client.organizations.search(query="twente", **kwargs)
    assert not httpx_mock.get_requests()


async def test_page_500_is_sent_and_page_501_raises(client, httpx_mock):
    httpx_mock.add_response(json=PAGE)
    await client.organizations.search(query="university", page=500)
    assert last_params(httpx_mock)["page"] == "500"
    with pytest.raises(ConfigurationError, match="max_offset"):
        await client.organizations.search(query="university", page=501)
    assert len(httpx_mock.get_requests()) == 1


async def test_batch_get_is_disabled(client):
    with pytest.raises(ConfigurationError, match="disabled"):
        await client.organizations.batch_get(["006hf6230"])


@pytest.mark.parametrize(
    ("operation", "call", "fixture", "fragment"),
    [
        pytest.param(
            "search",
            {"filters": {"country": "nl"}},
            ERRORS_FILTER,
            "filter key 'country' is illegal",
            id="search",
        ),
        pytest.param(
            "count",
            {"filters": {"country": "nl"}},
            ERRORS_FILTER,
            "filter key 'country' is illegal",
            id="count",
        ),
        pytest.param(
            "iterate",
            {"filters": {"country": "nl"}},
            ERRORS_FILTER,
            "filter key 'country' is illegal",
            id="iterate",
        ),
        pytest.param(
            "match_affiliation",
            {"affiliation": "University of Twente"},
            ERRORS_FILTER,
            "filter key 'country' is illegal",
            id="match_affiliation",
        ),
        pytest.param(
            "get",
            {"id": "006hf6230"},
            ERRORS_FILTER,
            "filter key 'country' is illegal",
            id="get",
        ),
        pytest.param(
            "search",
            {"query": "university", "params": {"page": 9000}},
            ERRORS_PAGE,
            "outside of range 1-500",
            id="page",
        ),
    ],
)
async def test_errors_body_raises_configuration_error(
    client, httpx_mock, operation, call, fixture, fragment
):
    """ROR reports rejected requests as HTTP 200 with an ``errors`` body."""
    httpx_mock.add_response(json=fixture)
    with pytest.raises(ConfigurationError, match=fragment):
        if operation == "search":
            await client.organizations.search(**call)
        elif operation == "count":
            await client.organizations.count(**call)
        elif operation == "iterate":
            [record async for record in client.organizations.iterate(**call)]
        elif operation == "match_affiliation":
            await client.organizations.match_affiliation(**call)
        else:
            await client.organizations.get(**call)


@pytest.mark.parametrize(
    ("errors", "fragment"),
    [
        ("a; b; c", "a; b; c"),
        (["first", "second"], "first; second"),
        (7, "7"),
    ],
)
async def test_errors_of_another_shape_stays_whole(
    client, httpx_mock, errors, fragment
):
    """An ``errors`` string is one message, not one character each."""
    httpx_mock.add_response(json={"errors": errors})
    with pytest.raises(ConfigurationError, match=fragment):
        await client.organizations.get("006hf6230")


async def test_filter_value_with_comma_is_rejected(client):
    with pytest.raises(ConfigurationError, match="no ',' or ':'"):
        await client.organizations.search({"types": "education,nonprofit"})


async def test_count_reads_number_of_results(client, httpx_mock):
    httpx_mock.add_response(json=PAGE)
    assert await client.organizations.count(query="university of twente") == 132
    assert last_params(httpx_mock) == {"page": "1", "query": "university of twente"}


async def test_count_forwards_query_options(client, httpx_mock):
    httpx_mock.add_response(json=PAGE)
    await client.organizations.count(
        {"status": "inactive"}, advanced="established:1961", all_status=True
    )
    assert last_params(httpx_mock) == {
        "filter": "status:inactive",
        "page": "1",
        "query.advanced": "established:1961",
        "all_status": "true",
    }


async def test_iterate_pages_until_total_without_duplicates(client, httpx_mock):
    first = [organization(f"{index:08x}") for index in range(20)]
    second = [organization(f"{index:08x}") for index in range(20, 40)]
    third = [organization(f"{index:08x}") for index in range(40, 45)]
    httpx_mock.add_response(json=envelope(first, number_of_results=45))
    httpx_mock.add_response(json=envelope(second, number_of_results=45))
    httpx_mock.add_response(json=envelope(third, number_of_results=45))

    records = [record async for record in client.organizations.iterate(query="x")]

    assert [r.url.params["page"] for r in httpx_mock.get_requests()] == [
        "1",
        "2",
        "3",
    ]
    assert len(records) == 45
    assert len({record.id for record in records}) == 45


async def test_iterate_limit_stops_after_one_page(client, httpx_mock):
    httpx_mock.add_response(
        json=envelope([organization(f"{index:08x}") for index in range(20)])
    )
    records = [
        record
        async for record in client.organizations.iterate(
            query="x", all_status=True, limit=5
        )
    ]
    assert len(records) == 5
    assert last_params(httpx_mock) == {
        "page": "1",
        "query": "x",
        "all_status": "true",
    }


async def test_iterate_forwards_query_options(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    records = [
        record
        async for record in client.organizations.iterate(
            {"status": ["inactive", "withdrawn"]},
            advanced="names.value:twente",
            all_status=True,
            limit=3,
        )
    ]
    assert records == []
    assert last_params(httpx_mock) == {
        "filter": "status:inactive,status:withdrawn",
        "page": "1",
        "query.advanced": "names.value:twente",
        "all_status": "true",
    }


async def test_iterate_stops_cleanly_at_the_offset_cap(client, httpx_mock, caplog):
    """One query serves at most 10,000 records; the walk stops with a warning."""
    for page_number in range(1, 501):
        page = envelope(
            [organization(f"{page_number:04x}{index:04x}") for index in range(20)],
            number_of_results=600_000,
        )
        httpx_mock.add_response(json=page)
    with caplog.at_level(logging.WARNING):
        records = [
            record async for record in client.organizations.iterate(query="hospital")
        ]
    assert len(records) == 10_000
    requests = httpx_mock.get_requests()
    assert len(requests) == 500
    assert requests[-1].url.params["page"] == "500"
    assert any(
        record.levelno == logging.WARNING and "offset cap" in record.getMessage()
        for record in caplog.records
    )


async def test_collect_and_first_forward_query_options(client, httpx_mock):
    httpx_mock.add_response(
        json=envelope([organization("006hf6230"), organization("021nxhr62")])
    )
    httpx_mock.add_response(json=envelope([organization("021nxhr62")]))

    records = await client.organizations.collect(
        advanced='names.value:"NSF"', all_status=True
    )
    first = await client.organizations.first(query="nsf")

    assert [record.id for record in records] == [
        "https://ror.org/006hf6230",
        "https://ror.org/021nxhr62",
    ]
    assert first is not None
    assert first.id == "https://ror.org/021nxhr62"
    collect_request, first_request = httpx_mock.get_requests()
    assert dict(collect_request.url.params) == {
        "page": "1",
        "query.advanced": 'names.value:"NSF"',
        "all_status": "true",
    }
    assert dict(first_request.url.params) == {"page": "1", "query": "nsf"}


async def test_first_returns_none_without_matches(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    assert await client.organizations.first(query="zzzzqqqqxyzzy") is None


@pytest.mark.parametrize("operation", ["search", "iterate", "collect", "first"])
async def test_page_size_raises_without_request(client, httpx_mock, operation):
    """ROR fixes pages at 20 records, so a page size would be a silent no-op."""
    with pytest.raises(ConfigurationError, match="does not support a page size"):
        if operation == "search":
            await client.organizations.search(query="nsf", page_size=50)
        elif operation == "iterate":
            [record async for record in client.organizations.iterate(page_size=50)]
        elif operation == "collect":
            await client.organizations.collect(page_size=50)
        else:
            await client.organizations.first(page_size=1)
    assert not httpx_mock.get_requests()


async def test_match_affiliation_request_and_candidates(client, httpx_mock):
    payload = load_fixture("affiliation.json")
    httpx_mock.add_response(json=payload)
    matches = await client.organizations.match_affiliation(
        "  University of Twente, Enschede, Netherlands "
    )
    assert last_params(httpx_mock) == {
        "affiliation": "University of Twente, Enschede, Netherlands"
    }
    assert len(matches) == 3
    chosen = [match for match in matches if match.chosen]
    assert len(chosen) == 1
    assert chosen[0].score == 1.0
    assert chosen[0].organization.display_name == "University of Twente"
    assert matches[0].substring == "University of Twente, Enschede, Netherlands"


async def test_match_affiliation_without_candidates(client, httpx_mock):
    """ROR answers an empty affiliation match with ``items: []`` and no meta."""
    httpx_mock.add_response(json={"number_of_results": 0, "items": []})
    assert await client.organizations.match_affiliation("zzzz qqqq xyzzy") == []


async def test_match_affiliation_rejects_blank_text(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.organizations.match_affiliation("   ")
    assert not httpx_mock.get_requests()


async def test_by_external_id_searches_every_spelling(client, httpx_mock):
    payload = load_fixture("search_page.json")
    payload["items"] = [
        organization(
            "006hf6230",
            external_ids=[
                {"type": "isni", "all": ["0000 0004 0399 8953"], "preferred": None}
            ],
        ),
        organization("027kueh35"),
    ]
    payload["number_of_results"] = 2
    httpx_mock.add_response(json=payload)
    httpx_mock.add_response(json=envelope([]))

    matches = await client.organizations.by_external_id(
        "0000000403998953", id_type="isni"
    )

    assert last_params(httpx_mock) == {
        "page": "1",
        "query.advanced": (
            'external_ids.all:"0000000403998953" '
            'OR external_ids.all:"0000 0004 0399 8953" '
            'OR external_ids.all:"0000-0004-0399-8953"'
        ),
        "all_status": "true",
    }
    assert [match.id for match in matches] == ["https://ror.org/006hf6230"]
    assert await client.organizations.by_external_id("9999 9999 9999 9999") == []


async def test_by_external_id_matches_hyphenated_isni(client, httpx_mock):
    """A hyphenated ISNI matches records that store the grouped spelling."""
    payload = envelope(
        [
            organization(
                "006hf6230",
                external_ids=[
                    {"type": "isni", "all": ["0000 0004 0399 8953"], "preferred": None}
                ],
            )
        ]
    )
    httpx_mock.add_response(json=payload)
    matches = await client.organizations.by_external_id(
        "0000-0004-0399-8953", id_type="isni"
    )
    assert last_params(httpx_mock)["query.advanced"] == (
        'external_ids.all:"0000-0004-0399-8953" '
        'OR external_ids.all:"0000 0004 0399 8953" '
        'OR external_ids.all:"0000000403998953"'
    )
    assert [match.id for match in matches] == ["https://ror.org/006hf6230"]


async def test_by_external_id_respects_id_type(client, httpx_mock):
    payload = envelope(
        [
            organization(
                "006hf6230", external_ids=[{"type": "wikidata", "all": ["Q1547084"]}]
            )
        ]
    )
    httpx_mock.add_response(json=payload)
    httpx_mock.add_response(json=payload)
    assert await client.organizations.by_external_id("q1547084") != []
    assert last_params(httpx_mock)["query.advanced"] == (
        'external_ids.all:"q1547084" OR external_ids.all:"Q1547084"'
    )
    assert await client.organizations.by_external_id("Q1547084", id_type="isni") == []


@pytest.mark.parametrize(
    "value", ["", "  ", 'a"b', "a\\b", "https://ror.org/006hf6230"]
)
async def test_by_external_id_rejects_unsearchable_values(client, httpx_mock, value):
    with pytest.raises(ConfigurationError):
        await client.organizations.by_external_id(value)
    assert not httpx_mock.get_requests()


async def test_by_funder_doi_uses_fundref_id(client, httpx_mock):
    httpx_mock.add_response(json=envelope([load_fixture("organization_funder.json")]))
    matches = await client.organizations.by_funder_doi(
        "https://doi.org/10.13039/100000001"
    )
    assert last_params(httpx_mock)["query.advanced"] == ('external_ids.all:"100000001"')
    assert [match.id for match in matches] == ["https://ror.org/021nxhr62"]
    with pytest.raises(ValueError, match="Not a Crossref Funder Registry DOI"):
        await client.organizations.by_funder_doi("10.1234/abc")


async def test_heartbeat_checks_the_api_host(client, httpx_mock):
    """The health check lives outside the ``v2`` prefix and answers ``OK`` as text."""
    url = "https://api.ror.org/heartbeat"
    httpx_mock.add_response(url=url, text="OK\n", headers={"content-type": "text/html"})
    assert await client.heartbeat() is True
    httpx_mock.add_response(
        url=url, text="Error", headers={"content-type": "text/html"}
    )
    assert await client.heartbeat() is False
    httpx_mock.add_response(url=url, status_code=503)
    with pytest.raises(APIError, match="status 503"):
        await client.heartbeat()
    assert [request.url.path for request in httpx_mock.get_requests()] == [
        "/heartbeat"
    ] * 3


async def test_base_url_override_points_elsewhere(httpx_mock, settings):
    httpx_mock.add_response(json=ORGANIZATION)
    httpx_mock.add_response(
        url="https://ror.example/heartbeat",
        text="OK",
        headers={"content-type": "text/html"},
    )
    client = RorClient(settings=settings, base_url="https://ror.example/v2/")
    async with client:
        await client.organizations.get("006hf6230")
        assert await client.heartbeat() is True
    assert [request.url.path for request in httpx_mock.get_requests()] == [
        "/v2/organizations/006hf6230",
        "/heartbeat",
    ]


async def test_rate_class_separates_zenodo(settings):
    """Zenodo search allows 30 requests a minute; the ROR API far more."""
    async with RorClient(settings=settings) as client:
        assert (
            client._rate_class(
                httpx.Request("GET", "https://api.ror.org/v2/organizations")
            )
            == "default"
        )
        assert (
            client._rate_class(httpx.Request("GET", "https://zenodo.org/api/records"))
            == "zenodo"
        )


async def test_mailto_kwarg_rides_user_agent(httpx_mock):
    httpx_mock.add_response(json=ORGANIZATION)
    settings = RorSettings(_env_file=None, mailto=None, user_agent=None)
    async with RorClient(settings=settings, mailto="kwarg@example.org") as client:
        await client.organizations.get("006hf6230")
    request = last_request(httpx_mock)
    assert "mailto:kwarg@example.org" in request.headers["user-agent"]


@pytest.mark.parametrize(
    "operation", ["search", "count", "iterate", "collect", "first"]
)
async def test_query_with_advanced_raises_without_request(
    client, httpx_mock, operation
):
    """ROR rejects query and query.advanced in one request, so check before sending."""
    call = getattr(client.organizations, operation)
    with pytest.raises(ConfigurationError, match="mutually exclusive"):
        if operation == "iterate":
            call(query="q", advanced='names.value:"twente"')
        else:
            await call(query="q", advanced='names.value:"twente"')
    assert not httpx_mock.get_requests()
