"""Regression tests for lobidgnd review fixes."""

import pytest

from bibliofabric import ConfigurationError, ValidationError
from bibliofabric.lobidgnd import LobidGndClient, LobidGndSettings, iter_gnd_jsonl


def _client() -> LobidGndClient:
    return LobidGndClient(
        settings=LobidGndSettings(_env_file=None, max_requests_per_second=None)
    )


def test_iter_gnd_jsonl_raises_validation_error(tmp_path) -> None:
    path = tmp_path / "bad.jsonl"
    path.write_text('{"gndIdentifier": 12345}\n', encoding="utf-8")
    with pytest.raises(ValidationError):
        list(iter_gnd_jsonl(path))


async def test_reconcile_unsupported_operations() -> None:
    async with _client() as client:
        assert client.reconcile.batch_size == 0
        with pytest.raises(ConfigurationError):
            await client.reconcile.get("1")
        with pytest.raises(ConfigurationError):
            await client.reconcile.search()
        with pytest.raises(ConfigurationError):
            await client.reconcile.count()


async def test_authorities_batch_field_and_window_validation() -> None:
    async with _client() as client:
        with pytest.raises(ConfigurationError):
            await client.authorities.batch_get(["118540238"], field="unsupported")
        with pytest.raises(ConfigurationError):
            await client.authorities.search(page_size=100, params={"from": 9950})
