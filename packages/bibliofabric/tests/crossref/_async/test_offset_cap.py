"""The Crossref offset window cap: iterate stops cleanly, search raises."""

import logging

import pytest

from bibliofabric import ConfigurationError


def journals_page(size: int, offset: int) -> dict:
    """A journal-list envelope of ``size`` records starting at ``offset``."""
    return {
        "status": "ok",
        "message-type": "journal-list",
        "message": {
            "total-results": 50000,
            "items": [
                {"title": [f"Journal {offset + index}"], "ISSN": ["2049-3630"]}
                for index in range(size)
            ],
        },
    }


async def test_journal_iterate_stops_at_the_10000_window_cap(
    httpx_mock, client, caplog
):
    for page in range(1, 11):
        httpx_mock.add_response(
            json=journals_page(1000, (page - 1) * 1000),
        )
    with caplog.at_level(logging.WARNING, logger="bibliofabric._async.resources"):
        journals = [journal async for journal in client.journals.iterate()]
    assert len(journals) == 10000
    assert len(httpx_mock.get_requests()) == 10
    assert httpx_mock.get_requests()[-1].url.params["offset"] == "9000"
    warning = caplog.records[0].message
    assert "10000-record offset cap" in warning
    assert "serving 10000 records" in warning


async def test_journal_search_past_the_window_cap_raises_before_a_request(
    httpx_mock, client
):
    with pytest.raises(ConfigurationError, match="window cap"):
        await client.journals.search(page=11, page_size=1000)
    assert httpx_mock.get_requests() == []
