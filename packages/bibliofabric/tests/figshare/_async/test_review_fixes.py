"""Unit tests for figshare review fixes."""

import pytest

import bibliofabric.figshare as figshare_pkg
from bibliofabric import ConfigurationError, NotFoundError, ValidationError
from bibliofabric.figshare import FigshareCollection, FigshareFunding, normalize_id

from ..conftest import ARTICLE_ID, BASE_URL, COLLECTION_ID, load_fixture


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


async def test_get_accepts_a_portal_doi_that_the_article_names_back(client, httpx_mock):
    httpx_mock.add_response(
        url=f"{BASE_URL}articles/8230757",
        json={"id": 8230757, "doi": "10.25387/g3.8230757.v1", "title": "Data"},
    )
    article = await client.articles.get("https://doi.org/10.25387/g3.8230757")
    assert article.id == 8230757
    assert httpx_mock.get_request().url.path == "/v2/articles/8230757"


async def test_get_rejects_a_doi_that_the_article_does_not_name(client, httpx_mock):
    httpx_mock.add_response(
        url=f"{BASE_URL}articles/8230757",
        json={"id": 8230757, "doi": "10.25387/g3.9999999.v1", "title": "Other"},
    )
    with pytest.raises(NotFoundError, match="does not name this article"):
        await client.articles.get("10.25387/g3.8230757")


FOURTU_LEGACY_DOI = "10.4121/uuid:916c86cd-3558-4672-829a-105c62985ab2"


async def test_get_resolves_an_older_fourtudata_doi_through_the_doi_lookup(
    client, httpx_mock
):
    listing = {
        "id": 12707642,
        "uuid": "0e53ddd5-33b7-44f2-9ca4-921880825e47",
        "doi": FOURTU_LEGACY_DOI,
        "title": "The Egg Model - data files",
    }
    httpx_mock.add_response(method="GET", json=[listing])
    httpx_mock.add_response(url=f"{BASE_URL}articles/12707642", json=listing)
    article = await client.articles.get(FOURTU_LEGACY_DOI)
    assert article.id == 12707642
    assert article.uuid == "0e53ddd5-33b7-44f2-9ca4-921880825e47"
    first, second = httpx_mock.get_requests()
    assert first.url.params["doi"] == FOURTU_LEGACY_DOI
    assert second.url.path == "/v2/articles/12707642"


async def test_get_answers_not_found_when_no_article_carries_the_doi(
    client, httpx_mock
):
    httpx_mock.add_response(method="GET", json=[])
    with pytest.raises(NotFoundError, match="carries the DOI"):
        await client.articles.get(FOURTU_LEGACY_DOI)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (
            "10.4121/10c96516-38ef-4a22-832c-7d33ac5d832f.v2",
            "10c96516-38ef-4a22-832c-7d33ac5d832f",
        ),
        (
            "https://doi.org/10.4121/10C96516-38EF-4A22-832C-7D33AC5D832F",
            "10c96516-38ef-4a22-832c-7d33ac5d832f",
        ),
        (
            "0E53DDD5-33B7-44F2-9CA4-921880825E47",
            "0e53ddd5-33b7-44f2-9ca4-921880825e47",
        ),
    ],
)
def test_normalize_id_reads_a_uuid_id(value, expected):
    assert normalize_id(value) == expected


def test_normalize_id_refuses_the_older_fourtudata_doi():
    with pytest.raises(ConfigurationError):
        normalize_id(FOURTU_LEGACY_DOI)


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
