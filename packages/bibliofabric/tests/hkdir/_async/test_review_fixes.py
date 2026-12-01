"""Regression tests for hkdir review fixes."""

import pytest

from bibliofabric import ConfigurationError, ValidationError
from bibliofabric.hkdir import HkdirClient, HkdirSettings, Publisher
from bibliofabric.hkdir.table_csv import iter_query_csv


def _client() -> HkdirClient:
    return HkdirClient(
        settings=HkdirSettings(_env_file=None, max_requests_per_second=None)
    )


async def test_search_rejects_query_and_level_exists_unsupported() -> None:
    async with _client() as client:
        with pytest.raises(ConfigurationError):
            await client.publishers.search(query="foo")
        with pytest.raises(ConfigurationError):
            await client.publisher_levels.exists(1)
        with pytest.raises(ConfigurationError):
            await client.journal_levels.exists(1)


async def test_search_csv_forwards_request_and_response(httpx_mock) -> None:
    httpx_mock.add_response(
        text="# status\nForlag id;Original tittel\nnot-an-int;Test\n"
    )
    async with _client() as client:
        with pytest.raises(ValidationError) as exc_info:
            async for _ in client.publishers.search_csv():
                pass
        assert exc_info.value.response is not None
        assert exc_info.value.request is not None


def test_iter_query_csv_keeps_hash_in_data_rows() -> None:
    text = (
        "# preamble\n"
        "Original tittel;Forlag id;Sist endret\n"
        "#Hashtag Press;1;2024-01-01\n"
    )
    rows = list(iter_query_csv(text, Publisher))
    assert len(rows) == 1
    assert rows[0].original_tittel == "#Hashtag Press"
