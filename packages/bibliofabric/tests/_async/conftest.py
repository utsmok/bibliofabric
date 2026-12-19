"""Fake API plumbing shared by the bibliofabric test suite.

Defines a tiny entity model, an unwrapper for a flat ``{"results": [...],
"total": n, "next_cursor": ...}`` envelope, three query dialects (page,
offset, cursor), and concrete resource clients used across test modules.
"""

from typing import Any, ClassVar

import httpx
import pytest
from pydantic import BaseModel

from bibliofabric import BaseApiClient, Resource
from bibliofabric.config import BaseApiSettings
from bibliofabric.ids import normalize_doi
from bibliofabric.paging import QueryDialect
from bibliofabric.unwrap import require_list

BASE_URL = "https://fake.test/api"


class Widget(BaseModel):
    id: str = ""
    title: str = ""
    doi: str | None = None


class FakeUnwrapper:
    """Unwraps the fake flat envelope; single-item bodies are the record itself."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        return require_list(body, "the fake API", "results")

    def item(self, body: Any) -> dict[str, Any]:
        return body

    def total(self, body: Any) -> int | None:
        return body.get("total")

    def next_cursor(self, body: Any) -> str | None:
        return body.get("next_cursor")

    def meta(self, body: Any) -> dict[str, Any]:
        return {key: value for key, value in body.items() if key != "results"}


PAGE_DIALECT = QueryDialect(
    page_size_param="pageSize",
    max_page_size=100,
    default_page_size=25,
    page_param="page",
    page_start=1,
    sort_param="sort",
    query_param="search",
    select_param="select",
)

OFFSET_DIALECT = QueryDialect(
    page_size_param="rows",
    max_page_size=100,
    page_param=None,
    offset_param="offset",
    page_start=1,
    sort_param="sort",
)

ZERO_START_DIALECT = QueryDialect(
    page_size_param="pageSize",
    max_page_size=100,
    page_param="page",
    page_start=0,
    sort_param="sort",
)

CURSOR_DIALECT = QueryDialect(
    page_size_param="pageSize",
    max_page_size=100,
    page_param=None,
    sort_param="sort",
    query_param="search",
    select_param="select",
    cursor_param="cursor",
    cursor_start="*",
)


class Widgets(Resource[Widget]):
    path = "works"
    model = Widget
    dialect: ClassVar[QueryDialect]


class PageWidgets(Widgets):
    dialect = PAGE_DIALECT


class OffsetWidgets(Widgets):
    dialect = OFFSET_DIALECT


class ZeroStartWidgets(Widgets):
    dialect = ZERO_START_DIALECT


class CursorWidgets(Widgets):
    dialect = CURSOR_DIALECT
    batch_size = 2


class DoiWidgets(CursorWidgets):
    def _normalize_id(self, value: str) -> str:
        return normalize_doi(value)


class FakeSettings(BaseApiSettings):
    """Test settings that never read the process environment or ``.env``.

    Every field ``BaseApiSettings`` could pick up from the environment is
    pinned explicitly, so exporting ``USER_AGENT``, ``FOLLOW_REDIRECTS``, or
    ``MAX_RETRIES`` cannot change test behavior; tests override through
    keyword arguments as usual.
    """

    def __init__(self, **kwargs: Any) -> None:
        defaults: dict[str, Any] = {
            "timeout": 30.0,
            "connect_timeout": None,
            "follow_redirects": False,
            "max_retries": 3,
            "max_retry_wait": 60.0,
            "max_retry_timeout": None,
            "max_requests_per_second": None,
            "max_concurrency": 10,
            "rate_limits": {},
            "max_requests_per_window": None,
            "window_seconds": None,
            "window_limits": {},
            "quota_exceeded": "wait",
            "max_quota_wait": 3600.0,
            "cache_enabled": False,
            "cache_ttl": 604800,
            "cache_sqlite_path": None,
            "user_agent": None,
            "mailto": None,
        }
        defaults.update(kwargs)
        super().__init__(_env_file=None, **defaults)


@pytest.fixture
def make_client(httpx_mock: Any):
    """Build a BaseApiClient whose HTTP traffic goes through pytest-httpx."""

    def _make(**kwargs: Any) -> BaseApiClient:
        http = httpx.AsyncClient(base_url=BASE_URL)
        kwargs.setdefault("settings", FakeSettings())
        return BaseApiClient(
            base_url=BASE_URL,
            unwrapper=FakeUnwrapper(),
            http_client=http,
            **kwargs,
        )

    return _make
