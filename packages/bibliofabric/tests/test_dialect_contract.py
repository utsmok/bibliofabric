"""Cross-client contract tests for ``QueryDialect.iterate_page_size``.

Every paginated dialect whose ``max_page_size`` exceeds ``default_page_size``
must declare an explicit ``iterate_page_size`` so ``Resource.iterate()`` and
``Resource.collect()`` do not silently fall back to small interactive page
sizes and multiply sequential HTTP requests.
"""

from __future__ import annotations

import importlib
import inspect
import json
import pkgutil

import httpx
from pytest_httpx import HTTPXMock

import bibliofabric
from bibliofabric.core import CoreClient, CoreSettings
from bibliofabric.core.dialect import CORE_DIALECT
from bibliofabric.dataverse import DataverseClient, DataverseSettings
from bibliofabric.dataverse.dialect import DATAVERSE_DIALECT
from bibliofabric.europepmc import EuropePmcClient, EuropePmcSettings
from bibliofabric.europepmc._async.resources import EUROPEPMC_DIALECT
from bibliofabric.figshare.dialect import FIGSHARE_UNPAGED_DIALECT
from bibliofabric.hal._async.resources import HAL_INSTANCE_DIALECT
from bibliofabric.ols.dialect import OLS_DIALECT
from bibliofabric.openlibrary import OpenLibraryClient, OpenLibrarySettings
from bibliofabric.openlibrary.dialect import (
    OPENLIBRARY_ENTRIES_DIALECT,
    OPENLIBRARY_SEARCH_DIALECT,
)
from bibliofabric.paging import QueryDialect
from bibliofabric.wanfang import WanfangClient, WanfangSettings
from bibliofabric.wanfang.dialect import WANFANG_DIALECT


def _discover_non_sync_dialects() -> list[tuple[str, QueryDialect]]:
    """Return every unique ``QueryDialect`` defined in non-``_sync`` modules."""
    seen: dict[int, tuple[str, QueryDialect]] = {}
    for modinfo in pkgutil.walk_packages(bibliofabric.__path__, prefix="bibliofabric."):
        parts = modinfo.name.split(".")
        if "_sync" in parts:
            continue
        module = importlib.import_module(modinfo.name)
        for name, obj in vars(module).items():
            if isinstance(obj, QueryDialect):
                seen.setdefault(id(obj), (f"{modinfo.name}.{name}", obj))
            elif (
                inspect.isclass(obj) and getattr(obj, "__module__", "") == modinfo.name
            ):
                for attr, val in vars(obj).items():
                    if isinstance(val, QueryDialect):
                        seen.setdefault(id(val), (f"{modinfo.name}.{name}.{attr}", val))
    return sorted(seen.values(), key=lambda item: item[0])


def _requires_iterate_page_size(dialect: QueryDialect) -> bool:
    """Return ``True`` when a dialect paginates and supports larger pages."""
    paginated = any(
        (
            dialect.page_param,
            dialect.offset_param,
            dialect.cursor_param,
            dialect.cursor_header,
        )
    )
    return (
        paginated
        and dialect.page_size_param is not None
        and dialect.max_page_size > dialect.default_page_size
    )


def test_paginated_dialects_define_iterate_page_size() -> None:
    """Every paginated dialect with headroom above default_page_size sets iterate_page_size."""
    dialects = _discover_non_sync_dialects()
    required = [
        (label, dialect)
        for label, dialect in dialects
        if _requires_iterate_page_size(dialect)
    ]
    assert len(required) >= 15

    missing = [
        f"{label} (default={dialect.default_page_size}, max={dialect.max_page_size})"
        for label, dialect in required
        if dialect.iterate_page_size is None
    ]
    assert not missing, (
        "Paginated QueryDialect definitions with max_page_size > default_page_size "
        "must declare an explicit iterate_page_size:\n"
        + "\n".join(f"  - {entry}" for entry in missing)
    )

    for label, dialect in required:
        assert dialect.iterate_page_size is not None, label
        assert (
            dialect.min_page_size <= dialect.iterate_page_size <= dialect.max_page_size
        ), f"{label}: iterate_page_size={dialect.iterate_page_size} out of bounds"


def test_unpaged_dialects_are_excluded_from_iterate_page_size_contract() -> None:
    """Unpaged dialects remain excluded from the iterate_page_size contract."""
    assert _requires_iterate_page_size(OLS_DIALECT) is False
    assert _requires_iterate_page_size(FIGSHARE_UNPAGED_DIALECT) is False


def test_high_ceiling_dialects_use_conservative_iterate_page_size() -> None:
    """10,000-row ceiling dialects use conservative iterate_page_size values."""
    for dialect in (
        HAL_INSTANCE_DIALECT,
        OPENLIBRARY_SEARCH_DIALECT,
        OPENLIBRARY_ENTRIES_DIALECT,
    ):
        assert dialect.iterate_page_size is not None
        assert dialect.default_page_size < dialect.iterate_page_size < 10_000


async def test_core_search_vs_iterate_page_size(httpx_mock: HTTPXMock) -> None:
    """CORE search() uses default_page_size (10); iterate() uses iterate_page_size (100)."""
    empty_payload = {"totalHits": 0, "results": []}
    httpx_mock.add_response(json=empty_payload)
    httpx_mock.add_response(json=empty_payload)

    settings = CoreSettings(
        _env_file=None,
        api_key=None,
        max_requests_per_second=None,
        max_retries=0,
    )
    async with CoreClient(settings=settings) as client:
        await client.works.search(query="climate")
        await client.works.collect(query="climate")

    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    assert requests[0].url.params["limit"] == str(CORE_DIALECT.default_page_size)
    assert requests[1].url.params["limit"] == str(CORE_DIALECT.iterate_page_size)


async def test_europepmc_search_vs_iterate_page_size(httpx_mock: HTTPXMock) -> None:
    """Europe PMC search() uses default_page_size (25); iterate() uses iterate_page_size (1000)."""
    empty_payload = {"hitCount": 0, "nextCursorMark": "*", "resultList": {"result": []}}
    httpx_mock.add_response(json=empty_payload)
    httpx_mock.add_response(json=empty_payload)

    settings = EuropePmcSettings(
        _env_file=None,
        max_requests_per_second=None,
        max_retries=0,
    )
    async with EuropePmcClient(settings=settings) as client:
        await client.articles.search(query="malaria")
        await client.articles.collect(query="malaria")

    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    assert requests[0].url.params["pageSize"] == str(
        EUROPEPMC_DIALECT.default_page_size
    )
    assert requests[1].url.params["pageSize"] == str(
        EUROPEPMC_DIALECT.iterate_page_size
    )


async def test_dataverse_search_vs_iterate_page_size(httpx_mock: HTTPXMock) -> None:
    """Dataverse search() uses default_page_size (10); iterate() uses iterate_page_size (500)."""
    empty_payload = {
        "status": "OK",
        "data": {"total_count": 0, "start": 0, "count_in_response": 0, "items": []},
    }
    httpx_mock.add_response(json=empty_payload)
    httpx_mock.add_response(json=empty_payload)

    settings = DataverseSettings(
        _env_file=None,
        api_key=None,
        max_requests_per_second=None,
        max_retries=0,
    )
    async with DataverseClient(settings=settings) as client:
        await client.search.search(query="climate")
        await client.search.collect(query="climate")

    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    assert requests[0].url.params["per_page"] == str(
        DATAVERSE_DIALECT.default_page_size
    )
    assert requests[1].url.params["per_page"] == str(
        DATAVERSE_DIALECT.iterate_page_size
    )


async def test_openlibrary_search_vs_iterate_page_size(httpx_mock: HTTPXMock) -> None:
    """Open Library search() uses default_page_size (100); iterate() uses iterate_page_size (500)."""
    empty_payload = {"numFound": 0, "docs": []}
    httpx_mock.add_response(json=empty_payload)
    httpx_mock.add_response(json=empty_payload)

    settings = OpenLibrarySettings(
        _env_file=None,
        max_requests_per_second=None,
        max_retries=0,
    )
    async with OpenLibraryClient(settings=settings) as client:
        await client.works.search(query="python")
        await client.works.collect(query="python")

    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    assert requests[0].url.params["limit"] == str(
        OPENLIBRARY_SEARCH_DIALECT.default_page_size
    )
    assert requests[1].url.params["limit"] == str(
        OPENLIBRARY_SEARCH_DIALECT.iterate_page_size
    )


async def test_wanfang_search_vs_iterate_page_size(httpx_mock: HTTPXMock) -> None:
    """Wanfang POST search() uses default_page_size (25); iterate() uses iterate_page_size (50)."""
    empty_payload = {"num_found": 0, "documents": []}

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=empty_payload)

    httpx_mock.add_callback(handler)
    httpx_mock.add_callback(handler)

    settings = WanfangSettings(
        _env_file=None,
        api_key="test-key",
        max_requests_per_second=None,
        max_retries=0,
    )
    async with WanfangClient(settings=settings) as client:
        await client.works.search(query="Title:AI")
        await client.works.collect(query="Title:AI")

    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    search_body = json.loads(requests[0].content)
    iterate_body = json.loads(requests[1].content)
    assert search_body["rows"] == WANFANG_DIALECT.default_page_size
    assert iterate_body["rows"] == WANFANG_DIALECT.iterate_page_size
