"""The _rate_class split (D-19): only top-level ``/works`` is the list class."""

import httpx
import pytest


def _request(path: str) -> httpx.Request:
    return httpx.Request("GET", f"https://api.crossref.org{path}")


@pytest.mark.parametrize(
    ("path", "expected_class"),
    [
        pytest.param("/v1/works", "list", id="works top level"),
        pytest.param("/v1/works/", "list", id="works top level trailing slash"),
        pytest.param("/works", "list", id="works top level bare"),
        pytest.param("/works/", "list", id="works top level bare trailing slash"),
        pytest.param("/v1/works/10.1038/nature12373", "single", id="work record"),
        pytest.param("/v1/funders/10.13039/100000001", "single", id="funder record"),
        pytest.param("/v1/licenses", "single", id="licenses list"),
        pytest.param("/v1/members/297/works", "single", id="member works"),
        pytest.param("/v1/journals/2049-3630/works", "single", id="journal works"),
        pytest.param("/v1/types/journal-article/works", "single", id="type works"),
    ],
)
def test_rate_class_only_top_level_works_is_list(client, path, expected_class):
    assert client._rate_class(_request(path)) == expected_class
