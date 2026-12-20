"""Tests for OpenAlex OQL/OQO methods and has_content.pdf filter."""

import json

import pytest

from bibliofabric.exceptions import ConfigurationError
from bibliofabric.openalex.filters import WorksFilters


def test_works_filters_has_content_pdf_alias():
    f = WorksFilters(has_content_pdf=True)
    dumped = f.model_dump(exclude_none=True, by_alias=True)
    assert dumped == {"has_content.pdf": True}


async def test_query_oql_and_oqo_post_to_root(httpx_mock, client):
    httpx_mock.add_response(
        method="POST", json={"meta": {"count": 1}, "results": [], "group_by": []}
    )
    res = await client.query_oql("get works from 2020", page=2, page_size=10)
    assert res["meta"]["count"] == 1
    req = httpx_mock.get_requests()[0]
    assert req.url.path == "/"
    assert req.url.params["page"] == "2"
    assert req.url.params["per_page"] == "10"
    assert json.loads(req.content) == {"oql": "get works from 2020"}

    oqo = {
        "get_rows": "works",
        "filter_rows": [{"column_id": "publication_year", "value": 2020}],
    }
    httpx_mock.add_response(
        method="POST", json={"meta": {"count": 2}, "results": [], "group_by": []}
    )
    res2 = await client.query_oqo(oqo)
    assert res2["meta"]["count"] == 2
    assert json.loads(httpx_mock.get_requests()[1].content) == {"oqo": oqo}


async def test_translate_oql_and_oqo_get_query_routes(httpx_mock, client):
    httpx_mock.add_response(
        method="GET",
        json={
            "oxurl": "/works?filter=publication_year:2020",
            "validation": {"valid": True},
        },
    )
    t1 = await client.translate_oql("get works from 2020")
    assert t1["validation"]["valid"] is True
    assert httpx_mock.get_requests()[0].url.path.startswith("/query/oql/")

    oqo = {
        "get_rows": "works",
        "filter_rows": [{"column_id": "publication_year", "value": 2020}],
    }
    httpx_mock.add_response(
        method="GET",
        json={"oql": "get works from 2020", "validation": {"valid": True}},
    )
    t2 = await client.translate_oqo(oqo)
    assert t2["oql"] == "get works from 2020"
    assert httpx_mock.get_requests()[1].url.path.startswith("/query/oqo/")


async def test_oql_oqo_reject_empty_inputs(client):
    with pytest.raises(ConfigurationError, match="oql"):
        await client.query_oql("   ")
    with pytest.raises(ConfigurationError, match="oqo"):
        await client.query_oqo({})
    with pytest.raises(ConfigurationError, match="oql"):
        await client.translate_oql("")
    with pytest.raises(ConfigurationError, match="oqo"):
        await client.translate_oqo({})
