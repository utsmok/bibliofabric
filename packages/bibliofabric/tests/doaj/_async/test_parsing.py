"""Parsing: real payloads served through the client."""

from bibliofabric.doaj import Article, Journal

from ..conftest import load_fixture

JOURNAL_PAGE = load_fixture("journal_by_issn.json")
ARTICLE_PAGE = load_fixture("article_by_doi.json")


async def test_journal_page_parses(client, httpx_mock):
    httpx_mock.add_response(json=JOURNAL_PAGE)
    page = await client.journals.search(query="issn:1932-6203")
    assert len(page.results) == 1
    record = page.results[0]
    assert isinstance(record, Journal)
    assert record.title == "PLoS ONE"
    assert page.total == 1
    assert page.page == 1
    assert page.next_cursor is None


async def test_article_page_parses(client, httpx_mock):
    httpx_mock.add_response(json=ARTICLE_PAGE)
    page = await client.articles.get("10.3389/fpubh.2020.00115")
    assert isinstance(page, Article)
    assert page.bibjson.journal is not None
    assert page.bibjson.journal.title == "Frontiers in Public Health"


async def test_article_convenience_properties(client, httpx_mock):
    httpx_mock.add_response(json=ARTICLE_PAGE)
    record = await client.articles.get("10.3389/fpubh.2020.00115")
    assert record.year == "2020"
    assert record.issns == ["2296-2565"]
    assert record.journal_title == "Frontiers in Public Health"
    abstract = record.abstract
    assert abstract is None or isinstance(abstract, str)


async def test_article_properties_from_the_record_route(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("article_get_by_id.json"))
    record = await client.articles.get("5714a995-9d9c-4d0e-8f7a-1")
    assert record.abstract is None  # the record route omits the abstract here
    assert record.year == "2020"
    assert record.journal_title == "Frontiers in Public Health"
    assert record.doi == "10.3389/fpubh.2020.00115"
