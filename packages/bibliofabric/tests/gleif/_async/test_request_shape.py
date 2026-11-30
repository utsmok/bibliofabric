"""Outgoing request shape: headers, parameter names, paging, filters, errors."""

import pytest

from bibliofabric import APIError, ConfigurationError, NotFoundError
from bibliofabric.gleif import (
    CompletionFilters,
    FieldModificationFilters,
    GleifClient,
    LeiRecordFilters,
)

from ..conftest import envelope, lei_record, load_fixture

RECORD = lei_record()
NOT_FOUND = load_fixture("notfound.json")
TOO_MANY = load_fixture("toomany.json")
BAD_FILTER = load_fixture("badfilter.json")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_params(httpx_mock) -> dict[str, str]:
    return dict(last_request(httpx_mock).url.params)


async def test_get_sends_uppercase_lei_and_json_api_accept(client, httpx_mock):
    httpx_mock.add_response(json={"data": RECORD})
    await client.lei_records.get(" 529900iyqrx2jssiza36 ")
    request = last_request(httpx_mock)
    assert request.url.path == "/api/v1/lei-records/529900IYQRX2JSSIZA36"
    assert dict(request.url.params) == {}
    assert request.headers["accept"] == "application/vnd.api+json"
    assert "bibliofabric.gleif/" in request.headers["user-agent"]


async def test_get_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(json=NOT_FOUND, status_code=404)
    with pytest.raises(NotFoundError):
        await client.lei_records.get("529900IYQRX2JSSIZA36")


async def test_filter_aliases_serialize_with_dotted_keys(client, httpx_mock):
    httpx_mock.add_response(json=envelope([RECORD]))
    await client.lei_records.search(
        LeiRecordFilters(
            country="DE",
            legal_name="krahn",
            registration_status="ISSUED",
            owned_by="529900IYQRX2JSSIZA36",
        )
    )
    params = last_params(httpx_mock)
    assert params["filter[entity.legalAddress.country]"] == "DE"
    assert params["filter[entity.legalName]"] == "krahn"
    assert params["filter[registration.status]"] == "ISSUED"
    assert params["filter[ownedBy]"] == "529900IYQRX2JSSIZA36"
    assert params["page[number]"] == "1"
    assert params["page[size]"] == "15"


async def test_search_sends_explicit_page_and_sort(client, httpx_mock):
    httpx_mock.add_response(json=envelope([RECORD]))
    await client.lei_records.search(
        {"country": "DE"}, page=3, page_size=50, sort="entity.legalName"
    )
    params = last_params(httpx_mock)
    assert params["page[number]"] == "3"
    assert params["page[size]"] == "50"
    assert params["sort"] == "entity.legalName"


async def test_search_clamps_page_size_to_the_cap(client, httpx_mock):
    httpx_mock.add_response(json=envelope([RECORD]))
    await client.lei_records.search(page_size=500)
    assert last_params(httpx_mock)["page[size]"] == "200"


async def test_unknown_upstream_parameter_surfaces_as_api_error(client, httpx_mock):
    httpx_mock.add_response(json=BAD_FILTER, status_code=400)
    with pytest.raises(APIError):
        await client.lei_records.search({"zzz": "1"})


async def test_iterate_walks_numbered_pages(client, httpx_mock):
    first = envelope([lei_record("529900IYQRX2JSSIZA36")], total=3)
    second = envelope([lei_record("549300O2RJD085G2U755")], total=3)
    httpx_mock.add_response(json=first)
    httpx_mock.add_response(json=second)
    httpx_mock.add_response(json=envelope([], total=3))
    collected = [
        record.lei async for record in client.lei_records.iterate({"country": "DE"})
    ]
    assert len(collected) == 2
    numbers = [
        dict(r.url.params).get("page[number]") for r in httpx_mock.get_requests()
    ]
    assert numbers == ["1", "2", "3"]
    sizes = {dict(r.url.params).get("page[size]") for r in httpx_mock.get_requests()}
    assert sizes == {"200"}


async def test_count_requests_one_record_per_page(client, httpx_mock):
    httpx_mock.add_response(json=envelope([RECORD], total=7))
    assert await client.lei_records.count() == 7
    params = last_params(httpx_mock)
    assert params["page[size]"] == "1"


async def test_batch_get_packs_filter_lei(client, httpx_mock):
    httpx_mock.add_response(json=envelope([RECORD, lei_record("549300O2RJD085G2U755")]))
    await client.lei_records.batch_get(["529900iyqrx2jssiza36", "549300o2rjd085g2u755"])
    params = last_params(httpx_mock)
    assert params["filter[lei]"] == ("529900IYQRX2JSSIZA36,549300O2RJD085G2U755")


async def test_batch_get_rejects_other_fields(client):
    with pytest.raises(ConfigurationError):
        await client.lei_records.batch_get(["DE"], field="country")


async def test_related_single_returns_none_on_404(client, httpx_mock):
    httpx_mock.add_response(json=NOT_FOUND, status_code=404)
    assert await client.lei_records.ultimate_parent("529900IYQRX2JSSIZA36") is None
    path = last_request(httpx_mock).url.path
    assert path == "/api/v1/lei-records/529900IYQRX2JSSIZA36/ultimate-parent"


async def test_direct_parent_hits_the_relationship_route(client, httpx_mock):
    httpx_mock.add_response(json={"data": lei_record("529900IYQRX2JSSIZA36")})
    parent = await client.lei_records.direct_parent("549300O2RJD085G2U755")
    assert parent is not None
    assert last_request(httpx_mock).url.path == (
        "/api/v1/lei-records/549300O2RJD085G2U755/direct-parent"
    )


async def test_ultimate_children_walks_until_total(client, httpx_mock):
    httpx_mock.add_response(
        json=envelope([lei_record("529900IYQRX2JSSIZA36")], total=1)
    )
    children = await client.lei_records.ultimate_children("529900IYQRX2JSSIZA36")
    assert [c.lei for c in children] == ["529900IYQRX2JSSIZA36"]
    assert len(httpx_mock.get_requests()) == 1


async def test_field_modifications_send_filter_aliases(client, httpx_mock):
    httpx_mock.add_response(json=envelope([], total=0))
    await client.lei_records.field_modifications(
        "529900IYQRX2JSSIZA36",
        FieldModificationFilters(record_type="LEI", modification_type="UPDATE"),
    )
    params = last_params(httpx_mock)
    assert params["filter[recordType]"] == "LEI"
    assert params["filter[modificationType]"] == "UPDATE"
    assert last_request(httpx_mock).url.path == (
        "/api/v1/lei-records/529900IYQRX2JSSIZA36/field-modifications"
    )


async def test_completions_send_field_and_q(client, httpx_mock):
    httpx_mock.add_response(json={"data": []})
    await client.autocompletions.search(
        CompletionFilters(field="fulltext"), query="bank"
    )
    params = last_params(httpx_mock)
    assert params["field"] == "fulltext"
    assert params["q"] == "bank"
    assert "page[size]" not in params


async def test_lei_issuer_jurisdictions_walks_the_sub_route(client, httpx_mock):
    httpx_mock.add_response(json={"data": []})
    out = await client.lei_issuers.jurisdictions("029200067A7K6CH0H586")
    assert out == []
    assert last_request(httpx_mock).url.path == (
        "/api/v1/lei-issuers/029200067A7K6CH0H586/jurisdictions"
    )


async def test_export_rejects_unknown_format(client):
    with pytest.raises(ConfigurationError):
        await client.export_lei_records("xml")


async def test_export_hits_the_export_host(client, httpx_mock):
    httpx_mock.add_response(content=b"LEI\n529900IYQRX2JSSIZA36\n")
    body = await client.export_lei_records(
        "csv", {"entity.legalAddress.country": "DE"}, sort="entity.legalName"
    )
    assert b"529900IYQRX2JSSIZA36" in body
    request = last_request(httpx_mock)
    assert str(request.url) == (
        "https://api.gleif.org/export/v1/lei-records.csv"
        "?filter%5Bentity.legalAddress.country%5D=DE&sort=entity.legalName"
    )
    assert request.headers["accept"] == "*/*"


async def test_sync_client_exists(client):
    assert isinstance(client, GleifClient)
