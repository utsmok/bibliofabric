"""The _rate_class split (D-19): only top-level ``/works`` is the list class."""

import httpx


def _request(path: str) -> httpx.Request:
    return httpx.Request("GET", f"https://api.crossref.org{path}")


def test_top_level_works_is_list_class(client):
    assert client._rate_class(_request("/v1/works")) == "list"
    assert client._rate_class(_request("/v1/works/")) == "list"
    assert client._rate_class(_request("/works")) == "list"
    assert client._rate_class(_request("/works/")) == "list"


def test_single_records_are_single_class(client):
    assert client._rate_class(_request("/v1/works/10.1038/nature12373")) == "single"
    assert client._rate_class(_request("/v1/funders/10.13039/100000001")) == "single"
    assert client._rate_class(_request("/v1/licenses")) == "single"


def test_scoped_works_routes_are_single_class(client):
    assert client._rate_class(_request("/v1/members/297/works")) == "single"
    assert client._rate_class(_request("/v1/journals/2049-3630/works")) == "single"
    assert client._rate_class(_request("/v1/types/journal-article/works")) == "single"
