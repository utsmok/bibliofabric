"""Ergonomics: constructor shortcuts, settings, and constants."""

import pydantic
import pytest

from bibliofabric.chemrxiv import (
    CHEMRXIV_API_BASE_URL,
    CHEMRXIV_MAX_PAGE_SIZE,
    ChemRxivClient,
    ChemRxivSettings,
    ItemFilters,
    sort_token,
)
from bibliofabric.exceptions import ConfigurationError

from ..conftest import BASE_URL, item, items_page, load_fixture

ITEM = load_fixture("item_by_id.json")


def user_agent(request) -> str:
    return request.headers["user-agent"]


async def test_mailto_reaches_the_user_agent(settings, httpx_mock):
    async with ChemRxivClient(settings=settings, mailto="x@example.org") as client:
        httpx_mock.add_response(json=ITEM)
        await client.items.get(ITEM["id"])
        assert "x@example.org" in user_agent(httpx_mock.get_requests()[-1])


async def test_settings_mailto_reaches_the_user_agent(httpx_mock):
    settings = ChemRxivSettings(_env_file=None, mailto="settings@example.org")
    async with ChemRxivClient(settings=settings) as client:
        httpx_mock.add_response(json=ITEM)
        await client.items.get(ITEM["id"])
        assert "settings@example.org" in user_agent(httpx_mock.get_requests()[-1])


async def test_base_url_override(settings, httpx_mock):
    httpx_mock.add_response(json=ITEM)
    async with ChemRxivClient(
        settings=settings, base_url="https://example.org/api"
    ) as client:
        await client.items.get(ITEM["id"])
        assert (
            httpx_mock.get_requests()[-1]
            .url.raw_path.decode()
            .startswith("/api/items/")
        )


async def test_env_prefix():
    settings = ChemRxivSettings(
        _env_file=None,
        max_requests_per_second=0.5,
        max_concurrency=2,
    )
    client = ChemRxivClient(settings=settings)
    assert client.settings.max_requests_per_second == 0.5
    assert client.settings.max_concurrency == 2


def test_default_base_url():
    assert CHEMRXIV_API_BASE_URL == BASE_URL
    assert CHEMRXIV_MAX_PAGE_SIZE == 50


def test_sort_token():
    assert sort_token("PUBLISHED_DATE_DESC") == "PUBLISHED_DATE_DESC"
    assert sort_token("views_count:asc") == "VIEWS_COUNT_ASC"
    with pytest.raises(ConfigurationError):
        sort_token("citation_count:up")


def test_item_filters_forbid_unknown_fields():
    with pytest.raises(pydantic.ValidationError):
        ItemFilters.model_validate({"unknown": "x"})


def test_item_fixture_validates():
    parsed = item("a" * 24)
    assert parsed["versionRefs"][0]["itemId"] == "a" * 24


def test_items_page_envelope():
    envelope = items_page([item("a" * 24)], total=7)
    assert envelope["totalCount"] == 7
    assert envelope["itemHits"][0]["item"]["id"] == "a" * 24
