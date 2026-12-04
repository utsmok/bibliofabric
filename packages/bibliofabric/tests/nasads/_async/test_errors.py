"""Error mapping: upstream status codes and empty lookups."""

import pytest

from bibliofabric import (
    APIError,
    AuthError,
    ConfigurationError,
    NotFoundError,
    RateLimitError,
)

from ..conftest import search_envelope


async def test_malformed_query_raises_api_error(client, httpx_mock):
    httpx_mock.add_response(
        status_code=400,
        json={
            "responseHeader": {"status": 400},
            "error": {"msg": "SyntaxError", "code": 400},
        },
    )
    with pytest.raises(APIError):
        await client.records.search(query="title:[unclosed")


async def test_too_many_requests_raises_rate_limit_error(client, httpx_mock):
    httpx_mock.add_response(status_code=429, json={"error": "daily quota"})
    with pytest.raises(RateLimitError):
        await client.records.search(query="star")


async def test_missing_token_raises_auth_error(client, httpx_mock):
    httpx_mock.add_response(status_code=401, json={})
    with pytest.raises(AuthError):
        await client.records.search(query="star")


async def test_get_with_no_hits_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(json=search_envelope([]))
    with pytest.raises(NotFoundError):
        await client.records.get("9999zzzz99.....XXX")


async def test_single_export_404_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(status_code=404, json="No result")
    with pytest.raises(NotFoundError):
        await client.exports.single("9999zzzz99.....XXX")


async def test_metrics_get_404_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(status_code=404, json="Unable to get results")
    with pytest.raises(NotFoundError):
        await client.metrics.get("9999zzzz99.....XXX")


async def test_library_get_404_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(status_code=404, json="Library not found")
    with pytest.raises(NotFoundError):
        await client.libraries.get("no-such-library-id")


async def test_vault_get_404_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(status_code=404, json="QID object not found")
    with pytest.raises(NotFoundError):
        await client.vault.get("ffffffffffffffffffffffffffffffff")


async def test_vault_execute_404_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(status_code=404, json="QID object not found")
    with pytest.raises(NotFoundError):
        await client.vault.execute("ffffffffffffffffffffffffffffffff")


async def test_metrics_compute_rejects_empty_and_string_bibcodes(client):
    with pytest.raises(ConfigurationError):
        await client.metrics.compute([])
    with pytest.raises(ConfigurationError):
        await client.metrics.compute("2003ApJS..148..175S")


async def test_libraries_get_rejects_an_empty_id(client):
    with pytest.raises(ConfigurationError):
        await client.libraries.get("  ")
