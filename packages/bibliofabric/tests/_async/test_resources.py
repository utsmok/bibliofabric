"""Query building, iteration, count, and batch_get across the three dialects."""

import logging
from collections.abc import Mapping, Sequence
from typing import Any, cast

import httpx
import pytest
from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import (
    APIError,
    BaseApiClient,
    ConfigurationError,
    NotFoundError,
    Page,
    QueryParameterAuth,
    Resource,
    ValidationError,
)
from bibliofabric.filters import serialize_bool, serialize_filter_params
from bibliofabric.paging import QueryDialect

from .conftest import (
    BASE_URL,
    CursorWidgets,
    DoiWidgets,
    FakeSettings,
    OffsetWidgets,
    PageWidgets,
    Widget,
    Widgets,
    ZeroStartWidgets,
)


class TagFilters(BaseModel):
    tag: str
    active: bool | None = None


def _json_page(
    items: list[dict], total: int | None = None, next_cursor: str | None = None
) -> dict:
    body: dict = {"results": items}
    if total is not None:
        body["total"] = total
    if next_cursor is not None:
        body["next_cursor"] = next_cursor
    return body


async def test_search_page_dialect_params(httpx_mock, make_client):
    url = f"{BASE_URL}/works?tag=x&active=true&pageSize=5&page=1&search=foo&select=id,title&sort=title&extra=1"
    httpx_mock.add_response(
        url=url, json=_json_page([{"id": "w1", "title": "T"}], total=1)
    )

    client = make_client()
    works = PageWidgets(client)
    page = await works.search(
        TagFilters(tag="x", active=True),
        query="foo",
        sort="title",
        select=["id", "title"],
        page_size=5,
        params={"extra": 1},
    )
    assert isinstance(page, Page)
    assert page.results == [Widget(id="w1", title="T")]
    assert page.total == 1
    assert page.next_cursor is None
    assert page.page == 1
    assert page.meta == {"total": 1}


async def test_search_offset_dialect_params(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?rows=3&offset=3", json=_json_page([], total=0)
    )
    client = make_client()
    works = OffsetWidgets(client)
    page = await works.search(page=2, page_size=3)
    assert page.page == 2


async def test_search_cursor_dialect_params(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=5&cursor=abc", json=_json_page([], total=0)
    )
    client = make_client()
    works = CursorWidgets(client)
    page = await works.search(cursor="abc", page_size=5)
    assert page.page is None


async def test_search_dict_filters_skip_none_and_format_bools(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?tag=x&active=false&pageSize=25&page=1",
        json=_json_page([], total=0),
    )
    client = make_client()
    page = await PageWidgets(client).search(
        {"tag": "x", "empty": None, "active": False}
    )
    assert page.results == []


async def test_search_rejects_positional_search_text(httpx_mock, make_client):
    client = make_client()
    with pytest.raises(ConfigurationError, match="query='water'"):
        await PageWidgets(client).search(cast(Any, "water"))
    assert httpx_mock.get_requests() == []


async def test_search_rejects_page_size_below_one(httpx_mock, make_client):
    client = make_client()
    works = PageWidgets(client)
    with pytest.raises(ConfigurationError, match="page_size must be at least 1"):
        await works.search(page_size=0)
    with pytest.raises(ConfigurationError, match="page_size must be at least 1"):
        await works.search(page_size=-5)
    with pytest.raises(ConfigurationError, match="page_size must be at least 1"):
        await works.collect(page_size=0)
    assert httpx_mock.get_requests() == []


async def test_search_on_error_skip_and_raise(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=25&page=1",
        json=_json_page([{"id": "w1"}, {"title": 123}], total=2),
    )
    client = make_client()
    failures: list[ValidationError] = []
    page = await PageWidgets(client).search(on_error="skip", failures=failures)
    assert [widget.id for widget in page.results] == ["w1"]
    assert len(failures) == 1
    assert failures[0].raw == {"title": 123}

    with pytest.raises(ConfigurationError, match="on_error"):
        await PageWidgets(client).search(on_error=cast(Any, "ignore"))


async def test_get_supports_int_id_select_params_and_rejects_empty(
    httpx_mock, make_client
):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works/42?select=id,title&extra=1",
        json={"id": "42", "title": "Answer"},
    )
    client = make_client()
    works = PageWidgets(client)
    widget = await works.get(42, select=["id", "title"], params={"extra": 1})
    assert widget.id == "42"
    with pytest.raises(ConfigurationError, match="non-empty"):
        await works.get("   ")


async def test_exists_head_200_and_404(httpx_mock, make_client):
    httpx_mock.add_response(url=f"{BASE_URL}/works/42", method="HEAD", status_code=200)
    httpx_mock.add_response(url=f"{BASE_URL}/works/99", method="HEAD", status_code=404)
    client = make_client(settings=FakeSettings(max_retries=0))
    works = PageWidgets(client)
    assert await works.exists(42) is True
    assert await works.exists("99") is False


async def test_per_instance_path_override(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/members/297/works/w1", json={"id": "w1", "title": "Scoped"}
    )
    client = make_client()
    scoped = PageWidgets(client, path="members/297/works")
    widget = await scoped.get("w1")
    assert widget.title == "Scoped"


async def test_iterate_cursor_two_pages(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=2&cursor=*",
        json=_json_page([{"id": "w1"}, {"id": "w2"}], total=3, next_cursor="c2"),
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=2&cursor=c2",
        json=_json_page([{"id": "w3"}], total=3),
    )
    client = make_client()
    checkpoints: list[tuple[int, str | None]] = []
    collected = [
        widget
        async for widget in CursorWidgets(client).iterate(
            page_size=2, on_page=lambda n, c: checkpoints.append((n, c))
        )
    ]
    assert [widget.id for widget in collected] == ["w1", "w2", "w3"]
    assert checkpoints == [(1, "c2"), (2, None)]


async def test_iterate_cursor_with_none_start_omits_initial_cursor(
    httpx_mock, make_client
):
    token_dialect = QueryDialect(
        page_size_param="limit",
        max_page_size=100,
        default_page_size=10,
        iterate_page_size=2,
        page_param=None,
        cursor_param="token",
        cursor_start=None,
    )

    class TokenWidgets(Widgets):
        dialect = token_dialect

    httpx_mock.add_response(
        url=f"{BASE_URL}/works?limit=2",
        json=_json_page([{"id": "w1"}, {"id": "w2"}], next_cursor="tok2"),
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?limit=2&token=tok2",
        json=_json_page([{"id": "w3"}]),
    )
    client = make_client()
    collected = await TokenWidgets(client).collect()
    assert [widget.id for widget in collected] == ["w1", "w2", "w3"]


async def test_iterate_cursor_resume(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=2&cursor=c2",
        json=_json_page([{"id": "w3"}], total=3),
    )
    client = make_client()
    collected = [
        widget
        async for widget in CursorWidgets(client).iterate(page_size=2, cursor="c2")
    ]
    assert [widget.id for widget in collected] == ["w3"]


async def test_iterate_cursor_stops_when_api_echoes_cursor(httpx_mock, make_client):
    # Solr-backed APIs return the request cursor unchanged once results run out.
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=2&cursor=c2",
        json=_json_page([{"id": "w3"}], total=3, next_cursor="c2"),
    )
    client = make_client()
    checkpoints: list[tuple[int, str | None]] = []
    collected = [
        widget
        async for widget in CursorWidgets(client).iterate(
            page_size=2, cursor="c2", on_page=lambda n, c: checkpoints.append((n, c))
        )
    ]
    assert [widget.id for widget in collected] == ["w3"]
    assert checkpoints == [(1, None)]


async def test_iterate_cursor_limit_and_zero_limit(httpx_mock, make_client):
    client = make_client()
    assert await CursorWidgets(client).collect(limit=0) == []
    assert await PageWidgets(client).collect(limit=0) == []
    assert httpx_mock.get_requests() == []
    with pytest.raises(ConfigurationError, match="non-negative"):
        CursorWidgets(client).iterate(limit=-1)

    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=2&cursor=*",
        json=_json_page([{"id": "w1"}, {"id": "w2"}], total=3, next_cursor="c2"),
    )
    checkpoints: list[tuple[int, str | None]] = []
    collected = [
        widget
        async for widget in CursorWidgets(client).iterate(
            page_size=2, limit=1, on_page=lambda n, c: checkpoints.append((n, c))
        )
    ]
    assert [widget.id for widget in collected] == ["w1"]
    assert checkpoints == [(1, "c2")]


async def test_iterate_cursor_on_error_skip_and_raise(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=2&cursor=*",
        json=_json_page([{"id": "w1"}, {"title": 123}], total=1),
    )
    client = make_client()
    failures: list[ValidationError] = []
    collected = [
        widget
        async for widget in CursorWidgets(client).iterate(
            page_size=2, on_error="skip", failures=failures
        )
    ]
    assert [widget.id for widget in collected] == ["w1"]
    assert len(failures) == 1
    assert failures[0].raw == {"title": 123}

    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=2&cursor=*",
        json=_json_page([{"title": 123}], total=1),
    )
    with pytest.raises(ValidationError) as excinfo:
        _ = [widget async for widget in CursorWidgets(client).iterate(page_size=2)]
    assert excinfo.value.raw == {"title": 123}
    assert excinfo.value.model_name == "Widget"
    assert excinfo.value.request is not None
    assert excinfo.value.response is not None


async def test_iterate_pages_from_one(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=2&page=1",
        json=_json_page([{"id": "w1"}, {"id": "w2"}]),
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=2&page=2", json=_json_page([])
    )
    client = make_client()
    checkpoints: list[tuple[int, str | None]] = []
    collected = [
        widget
        async for widget in PageWidgets(client).iterate(
            page_size=2, on_page=lambda n, c: checkpoints.append((n, c))
        )
    ]
    assert [widget.id for widget in collected] == ["w1", "w2"]
    assert checkpoints == [(1, None), (2, None)]


async def test_iterate_pages_on_error_skip_stops_at_total(httpx_mock, make_client):
    # total=2 and page 1 returns 2 records (1 invalid skipped): must stop
    # without issuing an extra page 2 request.
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=2&page=1",
        json=_json_page([{"id": "w1"}, {"title": 123}], total=2),
    )
    client = make_client()
    failures: list[ValidationError] = []
    collected = await PageWidgets(client).collect(
        page_size=2, on_error="skip", failures=failures
    )
    assert [widget.id for widget in collected] == ["w1"]
    assert len(failures) == 1
    assert len(httpx_mock.get_requests()) == 1


async def test_iterate_pages_from_zero(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=2&page=0", json=_json_page([{"id": "w1"}])
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=2&page=1", json=_json_page([])
    )
    client = make_client()
    collected = [
        widget async for widget in ZeroStartWidgets(client).iterate(page_size=2)
    ]
    assert [widget.id for widget in collected] == ["w1"]


async def test_iterate_offset_stops_at_total(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?rows=2&offset=0",
        json=_json_page([{"id": "w1"}, {"id": "w2"}], total=3),
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?rows=2&offset=2",
        json=_json_page([{"id": "w3"}], total=3),
    )
    client = make_client()
    collected = [widget async for widget in OffsetWidgets(client).iterate(page_size=2)]
    assert [widget.id for widget in collected] == ["w1", "w2", "w3"]


async def test_iterate_pages_limit_fires_on_page(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=2&page=1",
        json=_json_page([{"id": "w1"}, {"id": "w2"}]),
    )
    client = make_client()
    checkpoints: list[tuple[int, str | None]] = []
    collected = [
        widget
        async for widget in PageWidgets(client).iterate(
            page_size=2, limit=1, on_page=lambda n, c: checkpoints.append((n, c))
        )
    ]
    assert [widget.id for widget in collected] == ["w1"]
    assert checkpoints == [(1, None)]
    assert len(httpx_mock.get_requests()) == 1


async def test_count(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=1&page=1", json=_json_page([], total=42)
    )
    client = make_client()
    assert await PageWidgets(client).count() == 42


async def test_count_cursor_only_vs_hybrid_and_count_page_size(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=1&cursor=*", json=_json_page([], total=7)
    )
    client = make_client()
    assert await CursorWidgets(client).count() == 7

    hybrid_dialect = QueryDialect(
        page_size_param="rows",
        max_page_size=100,
        count_page_size=0,
        page_param=None,
        offset_param="offset",
        cursor_param="cursor",
    )

    class HybridWidgets(Widgets):
        dialect = hybrid_dialect

    httpx_mock.add_response(
        url=f"{BASE_URL}/works?rows=0&offset=0", json=_json_page([], total=99)
    )
    assert await HybridWidgets(client).count() == 99


_PATH_QUERY_DIALECT = QueryDialect(
    page_size_param="pageSize",
    max_page_size=100,
    default_page_size=25,
    page_param="page",
    page_start=1,
    sort_param="sort",
)


class _PathQueryWidgets(Widgets):
    """Carries the query in the path and a constant parameter, like DOAJ."""

    dialect = _PATH_QUERY_DIALECT

    def _default_params(self) -> dict[str, str]:
        return {"format": "json"}

    def _search_path(self, query: str | None) -> str:
        return f"works/search/{query or '*'}"


async def test_default_params_and_search_path_hooks(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works/search/foo?format=json&pageSize=5&page=1",
        json=_json_page([{"id": "w1"}], total=1),
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works/search/foo?format=json&pageSize=1&page=1",
        json=_json_page([], total=42),
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works/search/*?format=json&pageSize=1&page=1",
        json=_json_page([], total=99),
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works/search/foo?format=xml&pageSize=25&page=1",
        json=_json_page([{"id": "w1"}], total=1),
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works/search/*?format=json&id=w1&id=w2&pageSize=2",
        json=_json_page([{"id": "w1"}, {"id": "w2"}], total=2),
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works/search/bar?format=json&pageSize=25&page=1",
        json=_json_page([{"id": "w1"}], total=2),
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works/search/bar?format=json&pageSize=25&page=2",
        json=_json_page([{"id": "w2"}], total=2),
    )
    client = make_client()
    widgets = _PathQueryWidgets(client)

    page = await widgets.search(query="foo", page_size=5)
    assert [widget.id for widget in page.results] == ["w1"]
    assert await widgets.count(query="foo") == 42
    assert await widgets.count() == 99
    # Caller parameters win over the defaults.
    await widgets.search(query="foo", params={"format": "xml"})
    assert set(await widgets.batch_get(["w1", "w2"])) == {"w1", "w2"}
    assert [widget.id async for widget in widgets.iterate(query="bar")] == [
        "w1",
        "w2",
    ]

    # The defaults are no-ops, and a query is still rejected when nothing sends it.
    plain = PageWidgets(client)
    assert plain._search_path("foo") == "works"
    assert dict(plain._default_params()) == {}

    class _NoQueryWidgets(Widgets):
        dialect = _PATH_QUERY_DIALECT

    with pytest.raises(ConfigurationError, match="free-text query"):
        await _NoQueryWidgets(client).search(query="foo")


async def test_batch_get_chunking_and_concurrency(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?id=w1&id=w2&pageSize=2&select=id",
        json=_json_page([{"id": "w1"}, {"id": "w2"}]),
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?id=w3&pageSize=1&select=id",
        json=_json_page([{"id": "w3"}]),
    )
    client = make_client()
    result = await CursorWidgets(client).batch_get(["w1", "w2", "w3"], select=["id"])
    assert set(result) == {"w1", "w2", "w3"}
    assert result["w1"].id == "w1"
    assert len(httpx_mock.get_requests()) == 2


async def test_batch_get_empty_on_error_skip_and_caps_chunk_size(
    httpx_mock, make_client
):
    client = make_client()
    assert await CursorWidgets(client).batch_get([]) == {}
    assert httpx_mock.get_requests() == []

    with pytest.raises(ConfigurationError, match="concurrency"):
        await CursorWidgets(client).batch_get(["w1"], concurrency=0)
    with pytest.raises(ConfigurationError, match="batch_size"):
        await CursorWidgets(client).batch_get(["w1"], batch_size=-1)

    httpx_mock.add_response(
        url=f"{BASE_URL}/works?id=w1&id=w2&pageSize=2",
        json=_json_page([{"id": "w1"}, {"title": 123}]),
    )
    failures: list[ValidationError] = []
    result = await CursorWidgets(client).batch_get(
        ["w1", "w2"], on_error="skip", failures=failures
    )
    assert set(result) == {"w1"}
    assert len(failures) == 1
    assert failures[0].raw == {"title": 123}

    # Chunk size is capped at dialect.max_page_size so no results are dropped.
    small_dialect = QueryDialect(
        page_size_param="pageSize",
        max_page_size=2,
        default_page_size=2,
    )

    class SmallPageWidgets(Widgets):
        dialect = small_dialect
        batch_size = 10

    httpx_mock.add_response(
        url=f"{BASE_URL}/works?id=a&id=b&pageSize=2",
        json=_json_page([{"id": "a"}, {"id": "b"}]),
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?id=c&pageSize=1",
        json=_json_page([{"id": "c"}]),
    )
    capped = await SmallPageWidgets(client).batch_get(["a", "b", "c"], batch_size=5)
    assert set(capped) == {"a", "b", "c"}


async def test_batch_get_missing_ids_absent(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?id=w1&id=w2&pageSize=2",
        json=_json_page([{"id": "w1"}]),
    )
    client = make_client()
    result = await CursorWidgets(client).batch_get(["w1", "w2"])
    assert set(result) == {"w1"}


async def test_batch_get_chunk_size_hook_sees_select_and_params(
    httpx_mock, make_client
):
    """A resource caps a chunk by the call's fields through ``_batch_chunk_size``."""

    class HeavyWidgets(PageWidgets):
        batch_size = 10

        def _batch_chunk_size(
            self,
            size: int,
            *,
            select: Sequence[str] | None = None,
            params: Mapping[str, Any] | None = None,
        ) -> int:
            size = super()._batch_chunk_size(size, select=select, params=params)
            fields = [*(select or ()), str((params or {}).get("fields", ""))]
            return 1 if any("embedding" in field for field in fields) else size

    def echo(request: httpx.Request) -> httpx.Response:
        ids = request.url.params.get_list("id")
        return httpx.Response(200, json=_json_page([{"id": value} for value in ids]))

    def answer(chunks: int) -> None:
        # A callback answers one request, so register one per expected chunk.
        httpx_mock.reset()
        for _ in range(chunks):
            httpx_mock.add_callback(echo)

    client = make_client()

    # The heavy field in select splits two ids into two chunks of one.
    answer(2)
    result = await HeavyWidgets(client).batch_get(["w1", "w2"], select=["embedding"])
    assert set(result) == {"w1", "w2"}
    # Chunks run concurrently, so their order is not fixed.
    assert sorted(
        request.url.params["id"] for request in httpx_mock.get_requests()
    ) == [
        "w1",
        "w2",
    ]

    # The same field named through params splits the same way.
    answer(2)
    result = await HeavyWidgets(client).batch_get(
        ["w1", "w2"], params={"fields": "title,embedding"}
    )
    assert set(result) == {"w1", "w2"}
    assert len(httpx_mock.get_requests()) == 2

    # Without the heavy field both ids travel in one chunk.
    answer(1)
    result = await HeavyWidgets(client).batch_get(["w1", "w2"])
    assert set(result) == {"w1", "w2"}
    assert len(httpx_mock.get_requests()) == 1


async def test_batch_get_normalizes_keys(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?doi=10.1234/abc&pageSize=1",
        json=_json_page([{"id": "w9", "doi": "10.1234/ABC"}]),
    )
    client = make_client()
    result = await DoiWidgets(client).batch_get(
        ["https://doi.org/10.1234/ABC"], field="doi"
    )
    assert set(result) == {"10.1234/abc"}
    assert result["10.1234/abc"].id == "w9"


async def test_batch_get_keys_multi_valued_records_by_requested_id(
    httpx_mock, make_client
):
    # Deduplicated records carry several DOIs; the result must use the one asked for.
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?doi=10.1/b&pageSize=1",
        json=_json_page([{"id": "w1", "doi": "10.1/a"}]),
    )

    class MultiDoiWidgets(DoiWidgets):
        def _record_keys(self, entity: Widget, field: str) -> list[str]:
            return [self._normalize_id(doi) for doi in ("10.1/a", "10.1/B")]

    client = make_client()
    result = await MultiDoiWidgets(client).batch_get(["10.1/b"], field="doi")
    assert set(result) == {"10.1/b"}


async def test_batch_get_disabled(httpx_mock, make_client):
    client = make_client()

    class Disabled(PageWidgets):
        batch_size = 0

    with pytest.raises(ConfigurationError):
        await Disabled(client).batch_get(["w1"])


async def test_first_defaults_page_size_one_and_empty_returns_none(
    httpx_mock, make_client
):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=1&page=1", json=_json_page([{"id": "w1"}])
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=1&page=1", json=_json_page([])
    )
    client = make_client()
    widget = await PageWidgets(client).first()
    assert widget is not None
    assert widget.id == "w1"
    assert await PageWidgets(client).first() is None


async def test_first_unpaged_dialect_drops_page_size(httpx_mock, make_client):
    unpaged_dialect = QueryDialect(
        page_size_param=None,
        page_param=None,
        offset_param=None,
        cursor_param=None,
        sort_param=None,
    )
    client = make_client()
    works = PageWidgets(client, dialect=unpaged_dialect)

    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        json=_json_page([{"id": "w1"}, {"id": "w2"}]),
    )
    widget = await works.first()
    assert widget is not None
    assert widget.id == "w1"
    assert "pageSize" not in httpx_mock.get_requests()[0].url.params

    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        json=_json_page([{"id": "w3"}]),
    )
    widget = await works.first(page_size=5)
    assert widget is not None
    assert widget.id == "w3"
    assert "pageSize" not in httpx_mock.get_requests()[1].url.params


async def test_validation_error_carries_raw_payload_and_request(
    httpx_mock, make_client
):
    httpx_mock.add_response(url=f"{BASE_URL}/works/bad", json={"title": 123})
    client = make_client()
    with pytest.raises(ValidationError) as excinfo:
        await PageWidgets(client).get("bad")
    assert excinfo.value.raw == {"title": 123}
    assert excinfo.value.model_name == "Widget"
    assert excinfo.value.request is not None
    assert excinfo.value.response is not None


async def test_fail_fast_unsupported_search_kwargs(httpx_mock, make_client):
    minimal_dialect = QueryDialect(
        page_size_param=None,
        page_param=None,
        offset_param=None,
        cursor_param=None,
        sort_param=None,
        query_param=None,
        select_param=None,
    )

    class MinimalWidgets(Widgets):
        dialect = minimal_dialect

    client = make_client()
    works = MinimalWidgets(client)

    with pytest.raises(ConfigurationError, match="query_param"):
        await works.search(query="hello")
    with pytest.raises(ConfigurationError, match="select_param"):
        await works.search(select=["id"])
    with pytest.raises(ConfigurationError, match="sort_param"):
        await works.search(sort="title")
    with pytest.raises(ConfigurationError, match="cursor_param"):
        await works.search(cursor="*")
    with pytest.raises(ConfigurationError, match="page_param"):
        await works.search(page=2)
    with pytest.raises(ConfigurationError, match="select_param"):
        await works.get("w1", select=["id"])
    with pytest.raises(ConfigurationError, match="select_param"):
        await works.batch_get(["w1"], select=["id"])
    with pytest.raises(ConfigurationError, match="cursor_param"):
        works.iterate(cursor="abc")
    assert httpx_mock.get_requests() == []


async def test_unpaged_dialect_skips_page_size_and_iterates_once(
    httpx_mock, make_client
):
    unpaged_dialect = QueryDialect(
        page_size_param=None,
        page_param=None,
        offset_param=None,
        cursor_param=None,
        sort_param=None,
    )
    client = make_client()
    # Also verifies per-instance dialect override does not mutate class dialect.
    original_dialect = PageWidgets.dialect
    works = PageWidgets(client, dialect=unpaged_dialect)
    assert works.dialect is unpaged_dialect
    assert PageWidgets.dialect is original_dialect

    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        json=_json_page([{"id": "w1"}, {"id": "w2"}]),
    )
    page = await works.search()
    assert [w.id for w in page.results] == ["w1", "w2"]
    assert page.page is None

    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        json=_json_page([{"id": "w1"}, {"id": "w2"}]),
    )
    collected = await works.collect()
    assert [w.id for w in collected] == ["w1", "w2"]
    assert len(httpx_mock.get_requests()) == 2

    httpx_mock.add_response(
        url=f"{BASE_URL}/works?id=w1",
        json=_json_page([{"id": "w1"}]),
    )
    batched = await works.batch_get(["w1"])
    assert set(batched) == {"w1"}


async def test_max_offset_enforced_for_page_and_offset_but_not_cursor(
    httpx_mock, make_client
):
    capped_page = QueryDialect(
        page_size_param="per_page",
        max_page_size=100,
        default_page_size=10,
        page_param="page",
        page_start=1,
        max_offset=20,
        cursor_param="cursor",
    )
    capped_offset = QueryDialect(
        page_size_param="rows",
        max_page_size=100,
        default_page_size=10,
        page_param=None,
        offset_param="offset",
        page_start=1,
        max_offset=20,
    )
    client = make_client()
    page_works = PageWidgets(client, dialect=capped_page)
    offset_works = OffsetWidgets(client, dialect=capped_offset)

    # page=3 with size=10 -> offset=20 (allowed); page=4 -> offset=30 (rejected).
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?per_page=10&page=3", json=_json_page([])
    )
    await page_works.search(page=3, page_size=10)
    with pytest.raises(ConfigurationError, match="max_offset"):
        await page_works.search(page=4, page_size=10)

    # Cursor paging bypasses max_offset.
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?per_page=10&cursor=c99", json=_json_page([])
    )
    await page_works.search(cursor="c99", page_size=10)

    # Offset dialect enforcement.
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?rows=10&offset=20", json=_json_page([])
    )
    await offset_works.search(page=3, page_size=10)
    with pytest.raises(ConfigurationError, match="max_offset"):
        await offset_works.search(page=4, page_size=10)


async def test_fetch_batch_chunk_override_for_post_batch(httpx_mock, make_client):
    class PostBatchWidgets(CursorWidgets):
        async def _fetch_batch_chunk(
            self,
            field: str,
            chunk: list[str],
            *,
            select: Sequence[str] | None = None,
            params: Mapping[str, Any] | None = None,
        ) -> tuple[list[dict[str, Any]], httpx.Response]:
            params = {"fields": ",".join(select)} if select else None
            response = await self._client.request(
                "POST",
                f"{self.path}/batch",
                params=params,
                json={"ids": chunk},
                retry=True,
            )
            records = self._client._unwrapper.results(
                self._client._parse_body(response)
            )
            return records, response

    httpx_mock.add_response(
        url=f"{BASE_URL}/works/batch?fields=id,title",
        method="POST",
        match_json={"ids": ["w1", "w2"]},
        json=_json_page([{"id": "w1", "title": "A"}, {"title": 123}]),
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works/batch?fields=id,title",
        method="POST",
        match_json={"ids": ["w3"]},
        json=_json_page([{"id": "w3", "title": "C"}]),
    )
    client = make_client()
    failures: list[ValidationError] = []
    result = await PostBatchWidgets(client).batch_get(
        [" w1 ", "w2", "w1", "w3"],
        select=["id", "title"],
        on_error="skip",
        failures=failures,
    )
    assert set(result) == {"w1", "w3"}
    assert len(failures) == 1
    assert failures[0].raw == {"title": 123}
    assert len(httpx_mock.get_requests(method="POST")) == 2


async def test_bulk_list_adapter_cached_per_subclass_and_preserves_raw_error(
    httpx_mock, make_client
):
    class OtherWidget(BaseModel):
        code: int

    class OtherWidgets(Resource[OtherWidget]):
        path = "others"
        model = OtherWidget
        dialect = PageWidgets.dialect

    client = make_client()
    page_works = PageWidgets(client)
    other_works = OtherWidgets(client)

    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=25&page=1",
        json=_json_page([{"id": "w1"}, {"id": "w2"}]),
    )
    page = await page_works.search()
    assert [w.id for w in page.results] == ["w1", "w2"]
    first_adapter = PageWidgets._list_adapter
    assert first_adapter is not None

    # Second call reuses the cached adapter.
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=25&page=1",
        json=_json_page([{"id": "w3"}]),
    )
    await page_works.search()
    assert PageWidgets._list_adapter is first_adapter

    # Subclass with a different model gets its own adapter.
    httpx_mock.add_response(
        url=f"{BASE_URL}/others?pageSize=25&page=1",
        json=_json_page([{"code": 7}]),
    )
    other_page = await other_works.search()
    assert [o.code for o in other_page.results] == [7]
    assert OtherWidgets._list_adapter is not None
    assert OtherWidgets._list_adapter is not first_adapter

    # Validation error in a multi-record page falls back to _validate() and
    # attaches the exact offending record in .raw.
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=25&page=1",
        json=_json_page([{"id": "ok"}, {"title": 999}]),
    )
    with pytest.raises(ValidationError) as excinfo:
        await page_works.search()
    assert excinfo.value.raw == {"title": 999}
    assert excinfo.value.model_name == "Widget"
    assert excinfo.value.request is not None
    assert excinfo.value.response is not None

    # iterate(limit=1) only validates up to the limit, so a trailing bad record
    # beyond limit does not cause a spurious failure.
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=2&page=1",
        json=_json_page([{"id": "good"}, {"title": 999}]),
    )
    limited = await page_works.collect(page_size=2, limit=1)
    assert [w.id for w in limited] == ["good"]


class _WildcardPathWidgets(Widgets):
    """Carries the query in the path, mapping ``None`` and ``""`` to a wildcard."""

    dialect = _PATH_QUERY_DIALECT

    def _search_path(self, query: str | None) -> str:
        return f"works/search/{query or '*'}"


class _StrictPathWidgets(Widgets):
    """Carries the query in the path and rejects the wildcard form."""

    dialect = _PATH_QUERY_DIALECT

    def _search_path(self, query: str | None) -> str:
        if query is None:
            raise ConfigurationError("this route has no wildcard form")
        return f"works/search/{query}"


async def test_search_path_override_accepts_empty_query(httpx_mock, make_client):
    # The override check must not call _search_path(None) or compare paths, so
    # a subclass that maps the empty query to a wildcard stays usable.
    httpx_mock.add_response(
        url=f"{BASE_URL}/works/search/*?pageSize=25&page=1",
        json=_json_page([], total=7),
    )
    client = make_client()
    page = await _WildcardPathWidgets(client).search(query="")
    assert page.total == 7


async def test_search_path_override_tolerates_search_path_none_raising(
    httpx_mock, make_client
):
    # A subclass whose _search_path(None) raises must not break valid queries.
    httpx_mock.add_response(
        url=f"{BASE_URL}/works/search/foo?pageSize=25&page=1",
        json=_json_page([{"id": "w1"}], total=1),
    )
    client = make_client()
    page = await _StrictPathWidgets(client).search(query="foo")
    assert [widget.id for widget in page.results] == ["w1"]


class _Aliased(BaseModel):
    """A record whose only key is the validation alias of one field."""

    model_config = ConfigDict(populate_by_name=True)

    pub_year: str | None = Field(default=None, validation_alias="pubYear")


class _AliasedWidgets(Resource[_Aliased]):
    path = "works"
    model = _Aliased


class _Opaque(BaseModel):
    """Declares no fields; the foreign-record guard must not apply."""

    model_config = ConfigDict(extra="allow")


class _OpaqueWidgets(Resource[_Opaque]):
    path = "works"
    model = _Opaque


async def test_get_raises_validation_error_for_foreign_payload(httpx_mock, make_client):
    httpx_mock.add_response(url=f"{BASE_URL}/works/w1", json={"foo": "bar"})
    client = make_client()
    with pytest.raises(ValidationError) as excinfo:
        await PageWidgets(client).get("w1")
    error = excinfo.value
    assert error.raw == {"foo": "bar"}
    assert error.model_name == "Widget"
    assert error.request is not None
    assert error.response is not None
    assert "foo" in str(error)


async def test_get_accepts_alias_only_records(httpx_mock, make_client):
    httpx_mock.add_response(url=f"{BASE_URL}/works/w1", json={"pubYear": "2020"})
    client = make_client()
    entity = await _AliasedWidgets(client).get("w1")
    assert entity.pub_year == "2020"


async def test_get_with_fieldless_model_keeps_working(httpx_mock, make_client):
    httpx_mock.add_response(url=f"{BASE_URL}/works/w1", json={"anything": {"a": 1}})
    client = make_client()
    entity = await _OpaqueWidgets(client).get("w1")
    assert entity.model_extra == {"anything": {"a": 1}}


async def test_search_treats_foreign_records_as_validation_failures(
    httpx_mock, make_client
):
    body = _json_page([{"id": "w1"}, {"foo": "bar"}], total=2)
    httpx_mock.add_response(url=f"{BASE_URL}/works?pageSize=25&page=1", json=body)
    client = make_client()
    with pytest.raises(ValidationError) as excinfo:
        await PageWidgets(client).search()
    assert excinfo.value.raw == {"foo": "bar"}

    httpx_mock.add_response(url=f"{BASE_URL}/works?pageSize=25&page=1", json=body)
    failures: list[ValidationError] = []
    page = await PageWidgets(client).search(on_error="skip", failures=failures)
    assert [widget.id for widget in page.results] == ["w1"]
    assert len(failures) == 1
    assert failures[0].raw == {"foo": "bar"}


class _StrictUnwrapper:
    """Rejects an unexpected envelope, seeing only the parsed body."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        raise APIError("Upstream answer has no results", body=body)

    def item(self, body: Any) -> dict[str, Any]:
        raise NotFoundError("Upstream answered no record", body=body)

    def total(self, body: Any) -> int | None:
        raise APIError("Upstream answer has no total", body=body)

    def next_cursor(self, body: Any) -> str | None:
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        return {}


def _assert_names_the_call(
    error: APIError, body: dict, path: str = "/api/works"
) -> None:
    assert error.response is not None and error.response.status_code == 200
    assert error.request is not None and error.request.url.path == path
    assert error.body == body
    text = str(error)
    assert "status: 200" in text
    assert "custom_cred=***" in text
    assert "ultra_secret_val" not in text


async def test_unwrapper_errors_carry_the_call_that_produced_the_body(
    httpx_mock,
):
    # An unwrapper sees only the JSON body, so the resource adds the HTTP call
    # to the error it raises, with the credential redacted.
    body = {"unexpected": "envelope"}
    secret = "custom_cred=ultra_secret_val"
    list_url = f"{BASE_URL}/works?pageSize=25&page=1&{secret}"
    httpx_mock.add_response(url=list_url, json=body)
    httpx_mock.add_response(url=list_url, json=body)
    httpx_mock.add_response(url=f"{BASE_URL}/works/w1?{secret}", json=body)
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=1&page=1&{secret}", json=body
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?id=w1&id=w2&pageSize=2&{secret}", json=body
    )
    client = BaseApiClient(
        base_url=BASE_URL,
        settings=FakeSettings(),
        unwrapper=_StrictUnwrapper(),
        auth=QueryParameterAuth("custom_cred", "ultra_secret_val"),
        http_client=httpx.AsyncClient(base_url=BASE_URL),
    )
    works = PageWidgets(client)

    with pytest.raises(APIError) as excinfo:
        await works.search()
    _assert_names_the_call(excinfo.value, body)
    with pytest.raises(NotFoundError) as excinfo:
        await works.get("w1")
    _assert_names_the_call(excinfo.value, body, "/api/works/w1")
    with pytest.raises(APIError) as excinfo:
        await works.count()
    _assert_names_the_call(excinfo.value, body)
    with pytest.raises(APIError) as excinfo:
        async for _widget in works.iterate():
            pass
    _assert_names_the_call(excinfo.value, body)
    with pytest.raises(APIError) as excinfo:
        await works.batch_get(["w1", "w2"])
    _assert_names_the_call(excinfo.value, body)
    assert len(httpx_mock.get_requests()) == 5


def test_serialize_bool_styles():
    assert serialize_bool(value=True) == "true"
    assert serialize_bool(value=False) == "false"
    assert serialize_bool(value=True, style="one_zero") == "1"
    assert serialize_bool(value=False, style="one_zero") == "0"
    assert serialize_filter_params({"a": True, "b": "true"}, bool_style="one_zero") == {
        "a": "1",
        "b": "true",
    }


def test_min_page_size_validation():
    with pytest.raises(ConfigurationError, match="min_page_size must be positive"):
        QueryDialect(min_page_size=0)
    with pytest.raises(ConfigurationError, match="at most max_page_size"):
        QueryDialect(min_page_size=200)
    with pytest.raises(ConfigurationError, match="default_page_size"):
        QueryDialect(min_page_size=10, default_page_size=5)
    with pytest.raises(ConfigurationError, match="iterate_page_size"):
        QueryDialect(min_page_size=10, iterate_page_size=5)
    with pytest.raises(ConfigurationError, match="count_page_size must be 0 or"):
        QueryDialect(min_page_size=10, count_page_size=5)
    # A zero-row count query stays legal at any floor and never clamps.
    QueryDialect(count_page_size=0)


async def test_min_page_size_clamps_explicit_page_size(httpx_mock, make_client):
    floor_dialect = QueryDialect(
        page_size_param="pageSize",
        max_page_size=100,
        min_page_size=10,
        default_page_size=25,
        page_param="page",
        count_page_size=10,
    )

    class FloorWidgets(PageWidgets):
        dialect = floor_dialect

    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=10&page=1", json=_json_page([{"id": "w1"}])
    )
    client = make_client()
    await FloorWidgets(client).search(page_size=5)
    assert dict(httpx_mock.get_requests()[-1].url.params)["pageSize"] == "10"


async def test_first_and_count_clamp_to_min_page_size(httpx_mock, make_client):
    floor_dialect = QueryDialect(
        page_size_param="pageSize",
        max_page_size=100,
        min_page_size=10,
        default_page_size=25,
        page_param="page",
        count_page_size=10,
    )

    class FloorWidgets(PageWidgets):
        dialect = floor_dialect

    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=10&page=1", json=_json_page([{"id": "w1"}])
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=10&page=1", json=_json_page([], total=7)
    )
    client = make_client()
    assert await FloorWidgets(client).first() is not None
    assert await FloorWidgets(client).count() == 7
    for request in httpx_mock.get_requests():
        assert request.url.params["pageSize"] == "10"


async def test_bool_param_style_serializes_one_zero(httpx_mock, make_client):
    one_zero_dialect = QueryDialect(
        page_size_param="pageSize",
        max_page_size=100,
        default_page_size=25,
        page_param="page",
        bool_param_style="one_zero",
    )

    class OneZeroWidgets(PageWidgets):
        dialect = one_zero_dialect

    httpx_mock.add_response(
        url=f"{BASE_URL}/works?tag=x&active=1&page=1&pageSize=25",
        json=_json_page([]),
    )
    client = make_client()
    await OneZeroWidgets(client).search({"tag": "x", "active": True})
    params = dict(httpx_mock.get_requests()[-1].url.params)
    assert params["active"] == "1"
    assert params["tag"] == "x"


async def test_cursor_header_sends_header_not_query_param(httpx_mock, make_client):
    header_dialect = QueryDialect(
        page_size_param="pageSize",
        max_page_size=100,
        default_page_size=25,
        page_param="page",
        cursor_header="X-Cursor",
        next_cursor_header="X-Cursor",
    )

    class HeaderWidgets(PageWidgets):
        dialect = header_dialect

    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=25",
        json=_json_page([{"id": "w1"}]),
        headers={"x-cursor": "tok1"},
    )
    client = make_client()
    page = await HeaderWidgets(client).search(cursor="tok0")
    request = httpx_mock.get_requests()[-1]
    assert request.headers["x-cursor"] == "tok0"
    assert "cursor" not in dict(request.url.params)
    assert page.next_cursor == "tok1"


async def test_iterate_walks_header_cursors(httpx_mock, make_client):
    header_dialect = QueryDialect(
        page_size_param="pageSize",
        max_page_size=100,
        default_page_size=25,
        iterate_page_size=2,
        page_param="page",
        cursor_header="X-Cursor",
        next_cursor_header="X-Cursor",
    )

    class HeaderWidgets(PageWidgets):
        dialect = header_dialect

    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=2&page=1",
        json=_json_page([{"id": "w1"}]),
        headers={"x-cursor": "tok1"},
    )
    # The continuation drops the page key and rides the header; the walk ends
    # when the API stops sending it and the body has no cursor either.
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=2",
        json=_json_page([{"id": "w2"}]),
    )
    client = make_client()
    collected = await HeaderWidgets(client).collect()
    assert [widget.id for widget in collected] == ["w1", "w2"]
    requests = httpx_mock.get_requests()
    assert "x-cursor" not in requests[0].headers
    assert requests[1].headers["x-cursor"] == "tok1"


async def test_next_cursor_header_falls_back_to_body(httpx_mock, make_client):
    header_dialect = QueryDialect(
        page_size_param="pageSize",
        max_page_size=100,
        default_page_size=25,
        page_param="page",
        cursor_header="X-Cursor",
        next_cursor_header="X-Cursor",
    )

    class HeaderWidgets(PageWidgets):
        dialect = header_dialect

    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=25&page=1",
        json=_json_page([{"id": "w1"}], next_cursor="body-tok"),
    )
    client = make_client()
    page = await HeaderWidgets(client).search()
    assert page.next_cursor == "body-tok"


async def test_iterate_stops_at_the_offset_cap_with_a_warning(
    httpx_mock, make_client, caplog
):
    capped = QueryDialect(
        page_size_param="rows",
        max_page_size=100,
        default_page_size=10,
        page_param=None,
        offset_param="offset",
        page_start=1,
        max_offset=20,
    )
    client = make_client()
    works = OffsetWidgets(client, dialect=capped)
    for offset in (0, 10, 20):
        httpx_mock.add_response(
            url=f"{BASE_URL}/works?rows=10&offset={offset}",
            json=_json_page(
                [{"id": f"w{offset + index + 1}"} for index in range(10)], total=99
            ),
        )
    with caplog.at_level(logging.WARNING, logger="bibliofabric._async.resources"):
        collected = [widget async for widget in works.iterate(page_size=10)]
    assert [widget.id for widget in collected] == [f"w{n}" for n in range(1, 31)]
    assert len(httpx_mock.get_requests()) == 3
    warning = caplog.records[0].message
    assert "20-record offset cap" in warning
    assert "serving 30 records" in warning


async def test_iterate_stops_when_a_page_repeats_the_previous_page(
    httpx_mock, make_client, caplog
):
    records = [{"id": "w1"}, {"id": "w2"}]
    for page in (1, 2):
        httpx_mock.add_response(
            url=f"{BASE_URL}/works?pageSize=2&page={page}",
            json=_json_page(records),
        )
    client = make_client()
    with caplog.at_level(logging.WARNING, logger="bibliofabric._async.resources"):
        collected = [w async for w in PageWidgets(client).iterate(page_size=2)]
    assert [w.id for w in collected] == ["w1", "w2"]
    assert len(httpx_mock.get_requests()) == 2
    warning = caplog.records[0].message
    assert "page 2" in warning
    assert "repeats the previous page" in warning


async def test_iterate_cursor_clamps_default_page_size_to_limit(
    httpx_mock, make_client
):
    large_cursor = QueryDialect(
        page_size_param="rows",
        max_page_size=1000,
        default_page_size=25,
        iterate_page_size=1000,
        cursor_param="cursor",
        cursor_start="*",
    )
    client = make_client()
    works = CursorWidgets(client, dialect=large_cursor)
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?rows=10&cursor=*",
        json=_json_page(
            [{"id": f"w{i}"} for i in range(10)], total=5000, next_cursor="c2"
        ),
    )
    collected = await works.collect(limit=10)
    assert [w.id for w in collected] == [f"w{i}" for i in range(10)]
    assert len(httpx_mock.get_requests()) == 1

    # Also clamps when iterate_page_size is None (falls back to default_page_size=25).
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=5&cursor=*",
        json=_json_page(
            [{"id": f"d{i}"} for i in range(5)], total=100, next_cursor="c2"
        ),
    )
    collected_default = await CursorWidgets(client).collect(limit=5)
    assert [w.id for w in collected_default] == [f"d{i}" for i in range(5)]


async def test_iterate_pages_clamps_default_page_size_to_limit(httpx_mock, make_client):
    large_page = QueryDialect(
        page_size_param="pageSize",
        max_page_size=500,
        default_page_size=25,
        iterate_page_size=500,
        page_param="page",
        page_start=1,
    )
    client = make_client()
    works = PageWidgets(client, dialect=large_page)
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=10&page=1",
        json=_json_page([{"id": f"w{i}"} for i in range(10)], total=2000),
    )
    collected = await works.collect(limit=10)
    assert [w.id for w in collected] == [f"w{i}" for i in range(10)]
    assert len(httpx_mock.get_requests()) == 1

    # Also clamps when iterate_page_size is None (falls back to default_page_size=25).
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=4&page=1",
        json=_json_page([{"id": f"p{i}"} for i in range(4)], total=50),
    )
    collected_default = await PageWidgets(client).collect(limit=4)
    assert [w.id for w in collected_default] == [f"p{i}" for i in range(4)]


async def test_iterate_offset_clamps_default_page_size_to_limit(
    httpx_mock, make_client
):
    large_offset = QueryDialect(
        page_size_param="rows",
        max_page_size=2500,
        default_page_size=25,
        iterate_page_size=2500,
        page_param=None,
        offset_param="offset",
        page_start=1,
    )
    client = make_client()
    works = OffsetWidgets(client, dialect=large_offset)
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?rows=10&offset=0",
        json=_json_page([{"id": f"w{i}"} for i in range(10)], total=5000),
    )
    collected = await works.collect(limit=10)
    assert [w.id for w in collected] == [f"w{i}" for i in range(10)]
    assert len(httpx_mock.get_requests()) == 1


async def test_iterate_limit_above_iterate_page_size_keeps_constant_page_size(
    httpx_mock, make_client
):
    capped_page = QueryDialect(
        page_size_param="pageSize",
        max_page_size=100,
        default_page_size=25,
        iterate_page_size=3,
        page_param="page",
        page_start=1,
    )
    client = make_client()
    works = PageWidgets(client, dialect=capped_page)
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=3&page=1",
        json=_json_page([{"id": "w1"}, {"id": "w2"}, {"id": "w3"}], total=10),
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?pageSize=3&page=2",
        json=_json_page([{"id": "w4"}, {"id": "w5"}, {"id": "w6"}], total=10),
    )
    collected = await works.collect(limit=5)
    assert [w.id for w in collected] == ["w1", "w2", "w3", "w4", "w5"]
    assert len(httpx_mock.get_requests()) == 2


async def test_iterate_clamped_limit_respects_min_page_size(httpx_mock, make_client):
    floored = QueryDialect(
        page_size_param="s",
        min_page_size=20,
        max_page_size=100,
        default_page_size=20,
        iterate_page_size=100,
        count_page_size=20,
        page_param="p",
        page_start=1,
    )
    client = make_client()
    works = PageWidgets(client, dialect=floored)
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?s=20&p=1",
        json=_json_page([{"id": f"w{i}"} for i in range(20)], total=100),
    )
    collected = await works.collect(limit=5)
    assert [w.id for w in collected] == [f"w{i}" for i in range(5)]
    assert len(httpx_mock.get_requests()) == 1


async def test_iterate_unpaged_dialect_with_limit_omits_page_size(
    httpx_mock, make_client
):
    unpaged = QueryDialect(
        page_size_param=None,
        page_param=None,
    )
    client = make_client()
    works = PageWidgets(client, dialect=unpaged)
    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        json=_json_page([{"id": f"w{i}"} for i in range(10)]),
    )
    collected = await works.collect(limit=3)
    assert [w.id for w in collected] == ["w0", "w1", "w2"]
    assert len(httpx_mock.get_requests()) == 1


async def test_iterate_clamped_limit_with_on_error_skip_fetches_next_page(
    httpx_mock, make_client
):
    large_cursor = QueryDialect(
        page_size_param="rows",
        max_page_size=1000,
        default_page_size=25,
        iterate_page_size=1000,
        cursor_param="cursor",
        cursor_start="*",
    )
    client = make_client()
    works = CursorWidgets(client, dialect=large_cursor)
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?rows=2&cursor=*",
        json=_json_page([{"id": "w1"}, {"title": 123}], total=5, next_cursor="c2"),
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?rows=2&cursor=c2",
        json=_json_page([{"id": "w2"}, {"id": "w3"}], total=5, next_cursor="c3"),
    )
    failures: list[ValidationError] = []
    collected = await works.collect(limit=2, on_error="skip", failures=failures)
    assert [w.id for w in collected] == ["w1", "w2"]
    assert len(failures) == 1
    assert failures[0].raw == {"title": 123}
    assert len(httpx_mock.get_requests()) == 2


async def test_iterate_explicit_page_size_not_clamped_to_limit(httpx_mock, make_client):
    large_cursor = QueryDialect(
        page_size_param="rows",
        max_page_size=1000,
        default_page_size=25,
        iterate_page_size=1000,
        cursor_param="cursor",
        cursor_start="*",
    )
    client = make_client()
    works = CursorWidgets(client, dialect=large_cursor)
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?rows=10&cursor=*",
        json=_json_page(
            [{"id": f"w{i}"} for i in range(10)], total=50, next_cursor="c2"
        ),
    )
    collected = await works.collect(page_size=10, limit=3)
    assert [w.id for w in collected] == ["w0", "w1", "w2"]
    assert len(httpx_mock.get_requests()) == 1
