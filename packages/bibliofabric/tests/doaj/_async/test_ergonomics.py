"""Ergonomics regression tests: constructor shortcuts and id forms."""

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.doaj import DoajClient, DoajSettings

from ..conftest import load_fixture

JOURNAL_PAGE = load_fixture("journal_by_issn.json")
ARTICLE_RECORD = load_fixture("article_get_by_id.json")
JOURNAL_RECORD = load_fixture("journal_get_by_id.json")
RECORD_ID = ARTICLE_RECORD["id"]


def user_agent(request) -> str:
    return request.headers["user-agent"]


async def test_mailto_reaches_the_user_agent(settings, httpx_mock):
    async with DoajClient(settings=settings, mailto="x@example.org") as client:
        httpx_mock.add_response(json=ARTICLE_RECORD)
        await client.articles.get_by_id(RECORD_ID)
        request = httpx_mock.get_requests()[-1]
        assert "x@example.org" in user_agent(request)


async def test_mailto_overrides_the_settings_value(httpx_mock):
    settings = DoajSettings(
        _env_file=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
        mailto="settings@example.org",
    )
    async with DoajClient(settings=settings, mailto="x@example.org") as client:
        httpx_mock.add_response(json=ARTICLE_RECORD)
        await client.articles.get_by_id(RECORD_ID)
        request = httpx_mock.get_requests()[-1]
        assert "x@example.org" in user_agent(request)
        assert "settings@example.org" not in user_agent(request)


async def test_batch_get_raises_and_sends_no_request(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="get_by_id"):
        await client.journals.batch_get(["a", "b"])
    assert httpx_mock.get_requests() == []


async def test_get_by_id_accepts_a_doaj_url(client, httpx_mock):
    httpx_mock.add_response(json=ARTICLE_RECORD)
    record = await client.articles.get_by_id(f"https://doaj.org/article/{RECORD_ID}")
    assert record.id == RECORD_ID
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == f"/api/v4/articles/{RECORD_ID}"


async def test_get_by_id_rejects_an_issn_with_a_pointer_to_get(client, httpx_mock):
    with pytest.raises(ConfigurationError, match=r"get\('1932-6203'\)"):
        await client.journals.get_by_id("1932-6203")
    assert httpx_mock.get_requests() == []


async def test_get_by_id_rejects_a_doi_with_a_pointer_to_get(client, httpx_mock):
    with pytest.raises(ConfigurationError, match=r"get\('10\.3389"):
        await client.articles.get_by_id("10.3389/fpubh.2020.00115")
    assert httpx_mock.get_requests() == []


@pytest.mark.parametrize(
    ("issn", "expected"),
    [
        ("1932-6203", "search/journals/issn:1932-6203"),
        ("ISSN 1932-6203", "search/journals/issn:1932-6203"),
        ("https://doaj.org/toc/1932-6203", "search/journals/issn:1932-6203"),
    ],
)
async def test_journal_get_accepts_the_copied_id_forms(
    client, httpx_mock, issn, expected
):
    httpx_mock.add_response(json=JOURNAL_PAGE)
    journal = await client.journals.get(issn)
    assert journal.id == JOURNAL_RECORD["id"]
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == f"/api/v4/{expected}"
