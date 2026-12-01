"""Unit tests for figshare review fixes."""

import pytest

import bibliofabric.figshare as figshare_pkg
from bibliofabric import ConfigurationError
from bibliofabric.figshare import FigshareCollection, FigshareFunding


def test_figshare_funding_exported_and_collection_accepts_str_funding():
    assert "FigshareFunding" in figshare_pkg.__all__
    assert figshare_pkg.FigshareFunding is FigshareFunding
    coll = FigshareCollection.model_validate(
        {"funding": ["NSF"], "funding_list": ["NIH", {"title": "Grant"}]}
    )
    assert coll.funding == ["NSF"]
    assert len(coll.funding_list) == 2


async def test_institutions_unsupported_ops(client):
    assert client.institutions.batch_size == 0
    for op in ("get", "exists", "search", "collect", "first", "count"):
        with pytest.raises(ConfigurationError):
            method = getattr(client.institutions, op)
            if op in ("get", "exists"):
                await method("lboro")
            else:
                await method()


async def test_collection_and_project_articles_validate_sort(client):
    with pytest.raises(ConfigurationError):
        await client.collections.articles(8875204, sort="not_a_field")
    with pytest.raises(ConfigurationError):
        await client.projects.articles(123, sort="not_a_field")


async def test_article_download_sets_accept_wildcard(client, httpx_mock, tmp_path):
    httpx_mock.add_response(content=b"zipdata")
    dest = tmp_path / "archive.zip"
    await client.articles.download(35160265, dest)
    assert httpx_mock.get_request().headers["accept"] == "*/*"
