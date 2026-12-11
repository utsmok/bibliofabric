"""Unit tests for figshare review fixes."""

import pytest

import bibliofabric.figshare as figshare_pkg
from bibliofabric import ConfigurationError, ValidationError
from bibliofabric.figshare import FigshareCollection, FigshareFunding

from ..conftest import ARTICLE_ID, COLLECTION_ID, load_fixture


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


async def test_non_dict_records_raise_under_on_error_raise(client, httpx_mock):
    article = load_fixture("articles_page")[0]
    category = load_fixture("categories")[0]
    file_entry = load_fixture("files_list")[0]

    httpx_mock.add_response(json=[article, "not-a-record"])
    with pytest.raises(ValidationError, match="Failed to validate"):
        await client.collections.articles(COLLECTION_ID)

    httpx_mock.add_response(json=[category, None])
    with pytest.raises(ValidationError, match="Failed to validate"):
        await client.categories.list_all()

    httpx_mock.add_response(json=[article, 42])
    with pytest.raises(ValidationError, match="Failed to validate"):
        await client.institutions.filter_by(
            "lboro", resource_id="10.6084/m9.r", filename="data.zip"
        )

    httpx_mock.add_response(json=[file_entry, 42])
    with pytest.raises(ValidationError, match="Failed to validate"):
        await client.articles.files(ARTICLE_ID)


async def test_non_dict_records_are_skipped_and_recorded(client, httpx_mock):
    article = load_fixture("articles_page")[0]
    httpx_mock.add_response(json=[article, "junk", article])
    failures: list[ValidationError] = []
    page = await client.collections.articles(
        COLLECTION_ID, on_error="skip", failures=failures
    )
    assert len(page.results) == 2
    assert len(failures) == 1
    assert failures[0].raw == "junk"


async def test_list_page_rejects_a_non_array_body(client, httpx_mock):
    httpx_mock.add_response(json={"error": "unexpected object"})
    with pytest.raises(ValidationError, match="JSON array"):
        await client.collections.articles(COLLECTION_ID)
    assert httpx_mock.get_requests()[-1].url.path.endswith("/articles")
