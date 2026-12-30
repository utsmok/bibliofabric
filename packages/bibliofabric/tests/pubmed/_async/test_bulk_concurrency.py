"""Concurrency regression tests for PubMed bulk lookup methods."""

import httpx
import pytest

from bibliofabric import APIError, ConfigurationError
from bibliofabric._async import _concurrency
from bibliofabric.pubmed import PubmedClient, PubmedSettings


def _article_xml(pmids: list[str]) -> bytes:
    items = "".join(
        f"<PubmedArticle><MedlineCitation><PMID>{pmid}</PMID>"
        f"<Article><ArticleTitle>Title {pmid}</ArticleTitle></Article>"
        f"</MedlineCitation></PubmedArticle>"
        for pmid in pmids
    )
    return f"<PubmedArticleSet>{items}</PubmedArticleSet>".encode()


def _summary_json(pmids: list[str]) -> dict[str, object]:
    result: dict[str, object] = {"uids": pmids}
    for pmid in pmids:
        result[pmid] = {"uid": pmid, "title": f"Summary {pmid}"}
    return {"result": result}


async def test_records_by_ids_concurrency_order_and_cancellation():
    lock = _concurrency.Lock()
    inflight = 0
    peak = 0
    started: list[str] = []
    fail_first = False

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal inflight, peak
        pmids = request.url.params["id"].split(",")
        first_id = pmids[0]
        async with lock:
            started.append(first_id)
            inflight += 1
            peak = max(peak, inflight)
        try:
            if fail_first and first_id == "0":
                return httpx.Response(500, text="server error", request=request)
            await _concurrency.sleep(0.04 if first_id == "0" else 0.01)
            return httpx.Response(200, content=_article_xml(pmids), request=request)
        finally:
            async with lock:
                inflight -= 1

    settings = PubmedSettings(
        _env_file=None,
        max_requests_per_second=None,
        max_concurrency=2,
        max_retries=0,
        api_key=None,
    )
    ids = [str(i) for i in range(600)]  # 3 chunks of 200
    async with (
        httpx.AsyncClient(
            base_url="https://eutils.ncbi.nlm.nih.gov/entrez/eutils/",
            transport=httpx.MockTransport(handler),
        ) as http_client,
        PubmedClient(settings=settings, http_client=http_client) as client,
    ):
        # Default concurrency overlaps up to max_concurrency and keeps order.
        records = await client.records.by_ids(ids)
        assert [r.pmid for r in records] == ids
        assert peak == 2

        # Per-call override caps peak in-flight chunks to 1.
        peak = 0
        records = await client.records.by_ids(ids, concurrency=1)
        assert [r.pmid for r in records] == ids
        assert peak == 1

        # Non-positive concurrency raises ConfigurationError with zero requests.
        before = len(started)
        for bad in (0, -1):
            with pytest.raises(ConfigurationError, match="concurrency"):
                await client.records.by_ids(ids, concurrency=bad)
        assert len(started) == before

        # Sibling cancellation stops unstarted chunks on error.
        started.clear()
        fail_first = True
        with pytest.raises(APIError):
            await client.records.by_ids(ids, concurrency=1)
        assert "0" in started
        assert "400" not in started


async def test_summaries_by_ids_concurrency_order_and_cancellation():
    lock = _concurrency.Lock()
    inflight = 0
    peak = 0
    started: list[str] = []
    fail_first = False

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal inflight, peak
        pmids = request.url.params["id"].split(",")
        first_id = pmids[0]
        async with lock:
            started.append(first_id)
            inflight += 1
            peak = max(peak, inflight)
        try:
            if fail_first and first_id == "0":
                return httpx.Response(500, text="server error", request=request)
            await _concurrency.sleep(0.04 if first_id == "0" else 0.01)
            return httpx.Response(200, json=_summary_json(pmids), request=request)
        finally:
            async with lock:
                inflight -= 1

    settings = PubmedSettings(
        _env_file=None,
        max_requests_per_second=None,
        max_concurrency=2,
        max_retries=0,
        api_key=None,
    )
    ids = [str(i) for i in range(600)]  # 3 chunks of 200
    async with (
        httpx.AsyncClient(
            base_url="https://eutils.ncbi.nlm.nih.gov/entrez/eutils/",
            transport=httpx.MockTransport(handler),
        ) as http_client,
        PubmedClient(settings=settings, http_client=http_client) as client,
    ):
        summaries = await client.summaries.by_ids(ids)
        assert [s.uid for s in summaries] == ids
        assert peak == 2

        peak = 0
        summaries = await client.summaries.by_ids(ids, concurrency=1)
        assert [s.uid for s in summaries] == ids
        assert peak == 1

        before = len(started)
        for bad in (0, -1):
            with pytest.raises(ConfigurationError, match="concurrency"):
                await client.summaries.by_ids(ids, concurrency=bad)
        assert len(started) == before

        started.clear()
        fail_first = True
        with pytest.raises(APIError):
            await client.summaries.by_ids(ids, concurrency=1)
        assert "0" in started
        assert "400" not in started
