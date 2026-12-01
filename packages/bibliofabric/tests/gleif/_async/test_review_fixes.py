"""Unit tests for gleif review fixes."""

import pytest

from bibliofabric import ConfigurationError


async def test_collect_path_limit_and_null_meta(client, httpx_mock):
    with pytest.raises(ConfigurationError):
        await client.lei_records.direct_children("5493001KJTIIGC8Y1R12", limit=-1)
    assert (
        await client.lei_records.direct_children("5493001KJTIIGC8Y1R12", limit=0) == []
    )
    assert httpx_mock.get_requests() == []

    httpx_mock.add_response(json={"data": [], "meta": None})
    assert await client.lei_records.direct_children("5493001KJTIIGC8Y1R12") == []


async def test_completions_unsupported_ops(client):
    for res in (client.autocompletions, client.fuzzy_completions):
        assert res.batch_size == 0
        with pytest.raises(ConfigurationError):
            await res.get("x")
        with pytest.raises(ConfigurationError):
            await res.exists("x")
        with pytest.raises(ConfigurationError):
            await res.count()
