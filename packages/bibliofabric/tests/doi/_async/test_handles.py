"""Handle records, landing URLs, and the ``/api/handles/`` parameters."""

import pytest

from bibliofabric import APIError, ConfigurationError, NotFoundError, ValidationError

from ..conftest import load_fixture, load_json

HANDLE = load_fixture("handle_crossref.json")

#: A real DOI whose suffix carries parentheses, angle brackets, colons, and
#: a semicolon.
SICI_DOI = "10.1002/(SICI)1097-4636(199823)43:3<338::AID-JBM16>3.0.CO;2-B"


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


async def test_handle_reads_record(client, httpx_mock):
    httpx_mock.add_response(json=HANDLE)
    record = await client.handle("10.1038/nature12373")
    assert record.response_code == 1
    assert record.handle == "10.1038/nature12373"
    types = [value.type for value in record.values]
    assert types == ["URL", "700050", "HS_ADMIN"]
    assert last_request(httpx_mock).url.path == "/api/handles/10.1038/nature12373"
    assert not dict(last_request(httpx_mock).url.params)


async def test_handle_parses_url_and_admin_values(client, httpx_mock):
    httpx_mock.add_response(json=HANDLE)
    record = await client.handle("10.1038/nature12373")
    url_entry = record.values[0]
    assert url_entry.index == 1
    assert url_entry.ttl == 86400
    assert url_entry.timestamp == "2023-05-18T18:13:47Z"
    assert url_entry.data.format == "string"
    assert url_entry.data.value == "https://www.nature.com/articles/nature12373"
    admin = record.values[2]
    assert admin.data.format == "admin"
    assert admin.data.value is not None
    assert admin.data.value.handle == "0.na/10.1038"
    assert admin.data.value.index == 200


async def test_handle_parses_the_datacite_record(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("handle_datacite.json"))
    record = await client.handle("10.5281/zenodo.1238808")
    admin = record.values[0].data.value
    assert admin is not None
    assert admin.handle == "10.admin/codata"
    assert admin.index == 300
    assert record.values[1].data.value == "https://zenodo.org/record/1238808"

    body = load_json("handle_crossref.json")
    body["extra"] = "kept"
    body["values"][0]["note"] = "kept"
    httpx_mock.add_response(json=body)
    record = await client.handle("10.1038/nature12373")
    assert record.model_extra == {"extra": "kept"}
    assert record.values[0].model_extra == {"note": "kept"}


async def test_handle_sends_filters_and_auth(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("handle_type_url.json"))
    await client.handle("10.1038/nature12373", index=1, value_type="URL", auth=True)
    assert dict(last_request(httpx_mock).url.params) == {
        "index": "1",
        "type": "URL",
        "auth": "true",
    }


async def test_handle_repeats_index_and_type_and_sends_cert(client, httpx_mock):
    httpx_mock.add_response(json=HANDLE)
    await client.handle(
        "10.1038/nature12373", index=[1, 100], value_type=["URL", "HS_ADMIN"], cert=True
    )
    params = last_request(httpx_mock).url.params
    assert params.get_list("index") == ["1", "100"]
    assert params.get_list("type") == ["URL", "HS_ADMIN"]
    assert params["cert"] == "true"


@pytest.mark.parametrize("keyword", [{"index": [""]}, {"value_type": "  "}])
async def test_handle_rejects_blank_filter_values(client, httpx_mock, keyword):
    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.handle("10.1038/nature12373", **keyword)
    assert not httpx_mock.get_requests()


async def test_handle_rejects_a_boolean_filter_value(client, httpx_mock):
    """``True`` is not an index; the old code sent the string ``"True"``."""
    with pytest.raises(ConfigurationError, match="got True"):
        await client.handle("10.1038/nature12373", index=True)
    assert not httpx_mock.get_requests()


async def test_handle_rejects_a_scalar_filter_of_the_wrong_type(client, httpx_mock):
    """A scalar that is neither an int nor a str raises before a request."""
    with pytest.raises(ConfigurationError, match="index"):
        await client.handle("10.1038/nature12373", index=1.5)
    assert not httpx_mock.get_requests()


async def test_handle_raises_on_a_failure_response_code(client, httpx_mock):
    """An HTTP 200 body with a failure ``responseCode`` is an upstream error."""
    httpx_mock.add_response(
        json={"responseCode": 2, "message": "Service temporary down"}
    )
    with pytest.raises(APIError, match="responseCode 2") as exc_info:
        await client.handle("10.1038/nature12373")
    assert exc_info.value.response is not None
    assert exc_info.value.status_code == 200


async def test_handle_wraps_a_foreign_body_in_validation_error_with_the_http_context(
    client, httpx_mock
):
    httpx_mock.add_response(json=["not", "a", "record"])
    with pytest.raises(ValidationError, match="HandleRecord") as exc_info:
        await client.handle("10.1038/nature12373")
    assert exc_info.value.response is not None
    assert exc_info.value.request is not None
    assert exc_info.value.status_code == 200


async def test_handle_of_a_type_the_record_lacks_is_an_empty_record(client, httpx_mock):
    """The proxy answers 200 with ``responseCode`` 200 and no values."""
    httpx_mock.add_response(json=load_fixture("handle_values_not_found.json"))
    record = await client.handle("10.1038/nature12373", value_type="NOPE")
    assert record.response_code == 200
    assert record.values == []


async def test_handle_percent_encodes_the_doi(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("handle_sici.json"))
    record = await client.handle(f"https://doi.org/{SICI_DOI}")
    assert record.handle == SICI_DOI
    assert record.values[0].data.value.startswith("https://onlinelibrary.wiley.com")
    assert last_request(httpx_mock).url.raw_path == (
        b"/api/handles/10.1002/(SICI)1097-4636(199823)43:3%3C338::AID-JBM16%3E"
        b"3.0.CO;2-B"
    )


async def test_handle_rejects_a_malformed_doi_before_sending(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="Not a DOI name"):
        await client.handle("nonsense")
    assert not httpx_mock.get_requests()


async def test_handle_unknown_doi_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("handle_unknown.json"), status_code=404)
    with pytest.raises(NotFoundError):
        await client.handle("10.9999/nope")


async def test_landing_url_reads_url_entry_without_fetching(client, httpx_mock):
    httpx_mock.add_response(json=HANDLE)
    url = await client.landing_url("https://doi.org/10.1038/nature12373")
    assert url == "https://www.nature.com/articles/nature12373"
    assert len(httpx_mock.get_requests()) == 1


async def test_landing_url_raises_without_url_entry(client, httpx_mock):
    httpx_mock.add_response(
        json={
            "responseCode": 1,
            "handle": "10.1/abc",
            "values": [
                {
                    "index": 100,
                    "type": "HS_ADMIN",
                    "data": {
                        "format": "admin",
                        "value": {"handle": "0.na/10.1234", "index": 200},
                    },
                }
            ],
        }
    )
    with pytest.raises(APIError, match="no URL value") as exc_info:
        await client.landing_url("10.1234/abc")
    assert exc_info.value.response is not None
