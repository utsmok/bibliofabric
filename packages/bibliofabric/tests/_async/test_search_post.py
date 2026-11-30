"""The POST search dialect on ``Resource`` and the ``_next_cursor`` hook.

The GET behavior of every hook stays covered by ``test_resources.py``; these
tests pin the POST transport, the body-building override, POST retries, the
invalid ``search_method`` guard, and the ``Link`` header paging override.
"""

import json
from collections.abc import Mapping
from typing import Any, cast

import httpx
import pytest

from bibliofabric import ConfigurationError, Page
from bibliofabric.paging import parse_link_header

from .conftest import BASE_URL, CursorWidgets, PageWidgets, Widget


def _json_page(
    items: list[dict], total: int | None = None, next_cursor: str | None = None
) -> dict:
    body: dict = {"results": items}
    if total is not None:
        body["total"] = total
    if next_cursor is not None:
        body["next_cursor"] = next_cursor
    return body


class PostPageWidgets(PageWidgets):
    search_method = "POST"


class PostCursorWidgets(CursorWidgets):
    search_method = "POST"


class CriteriaWidgets(PageWidgets):
    """NIH RePORTER style override: the filters travel under ``criteria``."""

    search_method = "POST"

    def _build_search_body(self, query_params: Mapping[str, Any]) -> Any:
        body = dict(query_params)
        body["criteria"] = {"tag": body.pop("tag", None)}
        return body


class LinkPageWidgets(PageWidgets):
    def _next_cursor(self, response: httpx.Response, body: Any) -> str | None:
        return parse_link_header(response.headers.get("link")).get("next")


async def test_post_search_sends_get_params_as_json_body(httpx_mock, make_client):
    httpx_mock.add_response(json=_json_page([{"id": "w1", "title": "T"}], total=1))
    page = await PostPageWidgets(make_client()).search(
        {"tag": "x"}, query="foo", page_size=5, params={"extra": 1}
    )
    assert isinstance(page, Page)
    assert page.results == [Widget(id="w1", title="T")]
    request = httpx_mock.get_requests()[0]
    assert request.method == "POST"
    assert str(request.url) == f"{BASE_URL}/works"
    assert request.url.query == b""
    assert json.loads(request.content.decode()) == {
        "tag": "x",
        "pageSize": 5,
        "page": 1,
        "search": "foo",
        "extra": 1,
    }


async def test_post_count_sends_json_body(httpx_mock, make_client):
    httpx_mock.add_response(json=_json_page([], total=7))
    total = await PostPageWidgets(make_client()).count(params={"extra": 1})
    assert total == 7
    request = httpx_mock.get_requests()[0]
    assert request.method == "POST"
    assert json.loads(request.content.decode()) == {
        "pageSize": 1,
        "page": 1,
        "extra": 1,
    }


async def test_post_iterate_walks_two_pages(httpx_mock, make_client):
    httpx_mock.add_response(json=_json_page([{"id": "w1", "title": "A"}]))
    httpx_mock.add_response(json=_json_page([]))
    entities = [entity async for entity in PostPageWidgets(make_client()).iterate()]
    assert [entity.id for entity in entities] == ["w1"]
    requests = httpx_mock.get_requests()
    assert all(request.method == "POST" for request in requests)
    assert [json.loads(request.content.decode()) for request in requests] == [
        {"pageSize": 25, "page": 1},
        {"pageSize": 25, "page": 2},
    ]


async def test_post_batch_get_sends_chunk_as_json_body(httpx_mock, make_client):
    httpx_mock.add_response(
        json=_json_page([{"id": "w1", "title": "A"}, {"id": "w2", "title": "B"}])
    )
    result = await PostCursorWidgets(make_client()).batch_get(["w1", "w2"])
    assert set(result) == {"w1", "w2"}
    request = httpx_mock.get_requests()[0]
    assert request.method == "POST"
    assert request.url.query == b""
    assert json.loads(request.content.decode()) == {
        "pageSize": 2,
        "id": ["w1", "w2"],
    }


async def test_build_search_body_override_nests_keys(httpx_mock, make_client):
    httpx_mock.add_response(json=_json_page([], total=0))
    await CriteriaWidgets(make_client()).search({"tag": "x"}, page_size=5)
    request = httpx_mock.get_requests()[0]
    assert json.loads(request.content.decode()) == {
        "pageSize": 5,
        "page": 1,
        "criteria": {"tag": "x"},
    }


async def test_post_search_retries_a_503(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        method="POST",
        status_code=503,
        headers={"Retry-After": "0"},
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works", method="POST", json=_json_page([], total=0)
    )
    page = await PostPageWidgets(make_client()).search()
    assert page.total == 0
    assert len(httpx_mock.get_requests()) == 2


async def test_invalid_search_method_raises_before_any_request(httpx_mock, make_client):
    class PatchWidgets(PostPageWidgets):
        search_method = cast(Any, "PATCH")

    resource = PatchWidgets(make_client())
    with pytest.raises(ConfigurationError, match="search_method 'PATCH'"):
        await resource.search()
    assert httpx_mock.get_requests() == []


async def test_next_cursor_override_reads_link_header(httpx_mock, make_client):
    httpx_mock.add_response(
        json=_json_page([], total=0),
        headers={
            "Link": '<https://archive.softwareheritage.org/api/1/origin/search/https/?page=2>; rel="next"'
        },
    )
    page = await LinkPageWidgets(make_client()).search()
    assert page.next_cursor == (
        "https://archive.softwareheritage.org/api/1/origin/search/https/?page=2"
    )
