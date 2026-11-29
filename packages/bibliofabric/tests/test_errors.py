"""Pure helpers from ``bibliofabric.exceptions``."""

import httpx

from bibliofabric import attached_request


def test_attached_request_returns_the_request_when_attached():
    request = httpx.Request("GET", "https://api.test/works/1")
    response = httpx.Response(200, request=request)
    assert attached_request(response) is request


def test_attached_request_is_none_for_a_detached_response():
    response = httpx.Response(200, json={})
    assert attached_request(response) is None


def test_attached_request_is_none_without_a_response():
    assert attached_request(None) is None
