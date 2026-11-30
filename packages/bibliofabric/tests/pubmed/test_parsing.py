"""Parsing tests for the article XML parser and the envelope unwrapper."""

import httpx
import pytest

from bibliofabric import APIError, ConfigurationError
from bibliofabric.pubmed import DbField, PubmedArticle, Uid
from bibliofabric.pubmed.articlexml import parse_article_set
from bibliofabric.pubmed.unwrapper import PubmedUnwrapper

from .conftest import load_fixture_text


def _response(text: str) -> httpx.Response:
    """Build a real response around ``text``."""
    return httpx.Response(
        200, text=text, request=httpx.Request("GET", "https://example.org/efetch.fcgi")
    )


def _parse(text: str) -> list[PubmedArticle]:
    records = parse_article_set(_response(text))
    return [PubmedArticle.model_validate(record) for record in records]


def test_unwrapper_maps_esearch_idlist_to_uid_records():
    body = {
        "header": {"type": "esearch"},
        "esearchresult": {"count": "2", "idlist": ["111", "222"], "retmax": "2"},
    }
    unwrapper = PubmedUnwrapper()

    records = unwrapper.results(body)

    assert [Uid.model_validate(record).uid for record in records] == ["111", "222"]
    assert unwrapper.total(body) == 2
    assert unwrapper.next_cursor(body) is None
    assert unwrapper.meta(body) == {"retmax": "2"}


def test_unwrapper_raises_on_esearch_error():
    body = {"esearchresult": {"ERROR": "Invalid db name specified: nosuchdb"}}

    with pytest.raises(ConfigurationError, match="Invalid db name"):
        PubmedUnwrapper().results(body)


def test_unwrapper_orders_esummary_records_by_uids():
    body = {
        "result": {
            "uids": ["222", "111"],
            "111": {"uid": "111", "title": "one"},
            "222": {"uid": "222", "title": "two"},
        }
    }

    records = PubmedUnwrapper().results(body)

    assert [record["uid"] for record in records] == ["222", "111"]


def test_parse_article_set_rejects_error_document():
    text = load_fixture_text("efetch_error.xml")

    with pytest.raises(APIError, match="ID list is empty"):
        parse_article_set(_response(text))


def test_parse_article_set_rejects_unknown_root():
    with pytest.raises(APIError, match="unexpected root"):
        parse_article_set(_response("<wrong/>\n"))


def test_parse_real_article_record():
    records = parse_article_set(_response(load_fixture_text("efetch.xml")))

    assert len(records) == 1
    record = PubmedArticle.model_validate(records[0])
    citation = record.medline_citation
    assert citation is not None
    assert citation.pmid == "29141180"
    assert citation.status == "MEDLINE"
    assert citation.owner == "NLM"
    article = citation.article
    assert article is not None
    assert article.pub_model == "Print-Electronic"
    journal = article.journal
    assert journal is not None
    assert journal.issn == "1096-3634"
    assert journal.issn_type == "Electronic"
    issue = journal.journal_issue
    assert issue is not None and issue.volume == "85"
    pub_date = issue.pub_date
    assert pub_date is not None
    assert pub_date.year == "2019"
    assert pub_date.month == "Jan"
    assert journal.title
    assert article.languages == ["eng"]


def test_db_field_maps_yn_flags():
    field = DbField.model_validate(
        {
            "name": "PDAT",
            "isdate": "Y",
            "isnumerical": "N",
            "singletoken": "N",
            "hierarchy": "N",
            "ishidden": "N",
        }
    )

    assert field.isdate is True
    assert field.isnumerical is False
    assert field.ishidden is False
