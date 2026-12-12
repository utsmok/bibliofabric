"""A malformed page raises instead of reading as an empty result.

The fake envelope carries the records in ``results``; a page without that
key is a malformed or throttled answer. The unwrappers raise
:class:`APIError` for it, and ``search`` and ``iterate`` must propagate
the error, including in ``on_error='skip'`` mode, which only skips
record-level validation failures.
"""

import json

import httpx
import pytest

from bibliofabric.exceptions import APIError, ValidationError

from .conftest import CursorWidgets


async def test_search_raises_for_a_page_without_results(make_client, httpx_mock):
    client = make_client()
    httpx_mock.add_response(json={"total": 7})
    with pytest.raises(APIError) as excinfo:
        await CursorWidgets(client).search()
    assert "results" in str(excinfo.value)


async def test_iterate_raises_instead_of_yielding_nothing(make_client, httpx_mock):
    client = make_client()
    httpx_mock.add_response(json={"total": 7})
    with pytest.raises(APIError):
        async for _ in CursorWidgets(client).iterate():
            pass
    assert len(httpx_mock.get_requests()) == 1


async def test_skip_mode_still_raises_for_a_malformed_page(make_client, httpx_mock):
    client = make_client()
    httpx_mock.add_response(json={})
    with pytest.raises(APIError):
        async for _ in CursorWidgets(client).iterate(on_error="skip"):
            pass


async def test_an_html_body_raises_instead_of_reading_as_empty(make_client, httpx_mock):
    client = make_client()
    httpx_mock.add_response(
        status_code=200,
        text="<html><body>502 Bad Gateway</body></html>",
        headers={"content-type": "text/html"},
    )
    with pytest.raises(APIError) as excinfo:
        await CursorWidgets(client).search()
    assert "html" in str(excinfo.value).lower() or "502" in str(excinfo.value)


async def test_truncated_json_raises_instead_of_reading_as_empty(
    make_client, httpx_mock
):
    client = make_client()
    httpx_mock.add_response(
        status_code=200,
        content=json.dumps({"results": [{"id": "w1"}]})[:20].encode(),
        headers={"content-type": "application/json"},
    )
    with pytest.raises(APIError):
        await CursorWidgets(client).search()


async def test_a_legitimate_empty_page_stays_empty(make_client, httpx_mock):
    client = make_client()
    httpx_mock.add_response(json={"results": [], "total": 0})
    page = await CursorWidgets(client).search()
    assert page.results == []
    assert page.total == 0


async def test_broken_record_under_skip_is_collected_not_swallowed(
    make_client, httpx_mock
):
    client = make_client()
    httpx_mock.add_response(json={"results": [{"id": "w1"}, 42], "total": 2})
    failures: list[ValidationError] = []
    records = [
        record
        async for record in CursorWidgets(client).iterate(
            on_error="skip", failures=failures
        )
    ]
    assert [record.id for record in records] == ["w1"]
    assert len(failures) == 1
    assert isinstance(failures[0], ValidationError)


async def test_broken_record_without_skip_raises(make_client, httpx_mock):
    client = make_client()
    httpx_mock.add_response(json={"results": [{"id": "w1"}, 42], "total": 2})
    with pytest.raises(Exception) as excinfo:  # noqa: B017 - ValidationError
        async for _ in CursorWidgets(client).iterate():
            pass
    assert not isinstance(excinfo.value, httpx.HTTPError)
