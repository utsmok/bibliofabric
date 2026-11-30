"""Request shape and response parsing for the summaries resource (mocked)."""

import pytest

from bibliofabric import NotFoundError, ValidationError

from ..conftest import (
    esearch_history_envelope,
    esummary_envelope,
    load_fixture,
    summary_record,
)


async def test_get_by_uid(httpx_mock, client):
    httpx_mock.add_response(json=esummary_envelope([summary_record("111")]))

    summary = await client.summaries.get("111")

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/entrez/eutils/esummary.fcgi"
    assert request.url.params["db"] == "pubmed"
    assert request.url.params["id"] == "111"
    assert request.url.params["retmode"] == "json"
    assert summary.uid == "111"
    assert summary.doi == "10.1016/j.intimp.2026.117746"


async def test_get_unknown_uid_raises_not_found(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("esummary_error.json"))

    with pytest.raises(NotFoundError, match="cannot get document summary"):
        await client.summaries.get("99999999999")


async def test_by_ids_keeps_extra_keys(httpx_mock, client):
    httpx_mock.add_response(
        json=esummary_envelope([summary_record("111", pmcrefcount=7)])
    )

    summaries = await client.summaries.by_ids(["111"])

    assert summaries[0].pmcrefcount == 7


async def test_references_accept_structured_entries(httpx_mock, client):
    httpx_mock.add_response(
        json=esummary_envelope(
            [
                summary_record(
                    "111",
                    references=[
                        "Smith J. Some citation. Some Journal. 2026.",
                        {
                            "refsource": "Am J Hum Biol. 2026 Sep.",
                            "reftype": "Erratum in",
                            "pmid": 42681992,
                            "note": "",
                        },
                    ],
                )
            ]
        )
    )

    summaries = await client.summaries.by_ids(["111"])

    references = summaries[0].references
    assert references[0] == "Smith J. Some citation. Some Journal. 2026."
    structured = references[1]
    assert structured.reftype == "Erratum in"
    assert structured.pmid == 42681992


async def test_search_runs_history_flow(httpx_mock, client):
    httpx_mock.add_response(json=esearch_history_envelope(["111", "222"]))
    httpx_mock.add_response(
        json=esummary_envelope([summary_record("111"), summary_record("222")])
    )

    page = await client.summaries.search(query="CRISPR", page_size=2)

    esearch_request, esummary_request = httpx_mock.get_requests()
    assert esearch_request.url.params["usehistory"] == "y"
    assert esummary_request.url.params["query_key"] == "1"
    assert esummary_request.url.params["WebEnv"] == "MCID_test"
    assert esummary_request.url.params["retstart"] == "0"
    assert esummary_request.url.params["retmax"] == "2"
    assert page.total == 2
    assert [record.uid for record in page.results] == ["111", "222"]


async def test_search_empty_result_makes_one_request(httpx_mock, client):
    httpx_mock.add_response(json=esearch_history_envelope([]))

    page = await client.summaries.search(query="nothing matches this", page_size=5)

    assert page.results == []
    assert len(httpx_mock.get_requests()) == 1


async def test_search_offset_pages_by_retstart(httpx_mock, client):
    httpx_mock.add_response(json=esearch_history_envelope(["222"]))
    httpx_mock.add_response(json=esummary_envelope([summary_record("222")]))

    page = await client.summaries.search(query="CRISPR", page_size=2, start=2)

    assert httpx_mock.get_requests()[1].url.params["retstart"] == "2"
    assert page.page == 2


async def test_iterate_walks_until_empty_page(httpx_mock, client):
    httpx_mock.add_response(json=esearch_history_envelope(["111"]))
    httpx_mock.add_response(json=esummary_envelope([summary_record("111")]))
    httpx_mock.add_response(json=esearch_history_envelope([]))

    collected = await client.summaries.collect(query="CRISPR", page_size=1)

    assert [record.uid for record in collected] == ["111"]


async def test_iterate_limit_bounds_the_walk(httpx_mock, client):
    httpx_mock.add_response(json=esearch_history_envelope(["111", "222"]))
    httpx_mock.add_response(
        json=esummary_envelope([summary_record("111"), summary_record("222")])
    )
    httpx_mock.add_response(json=esearch_history_envelope(["333", "444"]))
    httpx_mock.add_response(
        json=esummary_envelope([summary_record("333"), summary_record("444")])
    )

    collected = await client.summaries.collect(query="CRISPR", page_size=2, limit=3)

    assert len(collected) == 3


async def test_on_error_skip_collects_failures(httpx_mock, client):
    httpx_mock.add_response(json=esearch_history_envelope(["111", "222"]))
    httpx_mock.add_response(
        json=esummary_envelope(
            [summary_record("111"), {"uid": "222", "authors": "bad"}]
        )
    )

    failures: list[ValidationError] = []
    page = await client.summaries.search(
        query="CRISPR", page_size=2, on_error="skip", failures=failures
    )

    assert [record.uid for record in page.results] == ["111"]
    assert len(failures) == 1
