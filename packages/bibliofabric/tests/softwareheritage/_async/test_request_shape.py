"""Outgoing request shape: paths, origin URL encoding, paging cursors, guards."""

import json

import httpx
import pytest

from bibliofabric import ConfigurationError, NotFoundError

from ..conftest import load_fixture

ORIGIN = load_fixture("origin_get.json")
SEARCH_PAGE = load_fixture("origin_search_page.json")
SEARCH_PAGE2 = load_fixture("origin_search_page2.json")
ORIGINS_PAGE = load_fixture("origins_page.json")
SNAPSHOT = load_fixture("snapshot.json")
NOT_FOUND = load_fixture("not_found_revision.json")


def last_request(httpx_mock) -> httpx.Request:
    return httpx_mock.get_requests()[-1]


def add_page(httpx_mock, fixture: dict, **extra_headers) -> None:
    headers = {
        ("x-total-count" if k == "x_total_count" else k): v
        for k, v in fixture.items()
        if k in ("link", "x_total_count")
    }
    headers.update(extra_headers)
    httpx_mock.add_response(json=fixture["body"], headers=headers)


def link_of(fixture: dict) -> str | None:
    header = fixture.get("link") or ""
    if 'rel="next"' not in header:
        return None
    return header.split("<", 1)[1].split(">", 1)[0]


async def test_get_embeds_the_origin_url_raw_and_accepts_json(client, httpx_mock):
    httpx_mock.add_response(json=ORIGIN["body"])
    origin = await client.origins.get("https://github.com/hylang/hy")
    assert origin.url == ORIGIN["body"]["url"]
    request = last_request(httpx_mock)
    assert request.url.path == "/api/1/origin/https://github.com/hylang/hy/get/"
    assert request.headers["accept"] == "application/json"


async def test_get_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(json=NOT_FOUND, status_code=404)
    with pytest.raises(NotFoundError):
        await client.origins.get("https://example.com/missing")
    assert (
        last_request(httpx_mock).url.path
        == "/api/1/origin/https://example.com/missing/get/"
    )


async def test_search_sends_limit_and_reads_total_from_the_header(client, httpx_mock):
    add_page(httpx_mock, SEARCH_PAGE)
    page = await client.origins.search(query="hylang", page_size=2)
    assert page.total == int(SEARCH_PAGE["x_total_count"])
    assert len(page) == len(SEARCH_PAGE["body"])
    request = last_request(httpx_mock)
    assert request.url.path == "/api/1/origin/search/hylang/"
    assert request.url.params["limit"] == "2"


async def test_search_requires_a_pattern(client, httpx_mock):
    with pytest.raises(ConfigurationError):
        await client.origins.search()
    assert httpx_mock.get_requests() == []


async def test_search_rejects_sort_select_and_page(client, httpx_mock):
    with pytest.raises(ConfigurationError):
        await client.origins.search(query="hy", sort="url")
    with pytest.raises(ConfigurationError):
        await client.origins.search(query="hy", select=["url"])
    with pytest.raises(ConfigurationError):
        await client.origins.search(query="hy", page=2)
    assert httpx_mock.get_requests() == []


async def test_search_resumes_from_a_link_cursor(client, httpx_mock):
    add_page(httpx_mock, SEARCH_PAGE2)
    next_url = link_of(SEARCH_PAGE)
    page = await client.origins.search(query="hylang", cursor=next_url)
    assert len(page) == len(SEARCH_PAGE2["body"])
    assert page.next_cursor is None
    request = last_request(httpx_mock)
    assert request.url.host == "archive.softwareheritage.org"
    assert request.url.path == "/api/1/origin/search/hylang/"
    assert "page_token" in str(request.url)


async def test_search_guards_the_page_size(client, httpx_mock):
    with pytest.raises(ConfigurationError):
        await client.origins.search(query="hy", page_size=0)
    with pytest.raises(ConfigurationError):
        await client.origins.search(query="hy", page_size=1001)
    assert httpx_mock.get_requests() == []


async def test_iterate_without_a_pattern_walks_the_origins_listing(client, httpx_mock):
    add_page(httpx_mock, ORIGINS_PAGE)
    next_url = link_of(ORIGINS_PAGE)
    assert next_url is not None
    body2 = {"url": "https://example.com/second"}
    httpx_mock.add_response(json=[body2])
    origins = [origin async for origin in client.origins.iterate(page_size=3, limit=10)]
    assert [origin.url for origin in origins] == [
        *(row["url"] for row in ORIGINS_PAGE["body"]),
        "https://example.com/second",
    ]
    first, second = httpx_mock.get_requests()
    assert first.url.path == "/api/1/origins/"
    assert first.url.params["origin_count"] == "3"
    assert second.url.path == "/api/1/origins/"
    assert "page_token" in str(second.url)


async def test_iterate_visits_walks_link_pages(client, httpx_mock):
    page = load_fixture("origin_visits_page.json")
    page2 = load_fixture("origin_visits_page2.json")
    add_page(httpx_mock, page)
    httpx_mock.add_response(json=page2["body"])
    visits = [
        visit
        async for visit in client.origins.iterate_visits(
            "https://github.com/hylang/hy", page_size=3
        )
    ]
    assert len(visits) == len(page["body"]) + len(page2["body"])
    first, second = httpx_mock.get_requests()
    assert first.url.path == "/api/1/origin/https://github.com/hylang/hy/visits/"
    assert first.url.params["per_page"] == "3"
    assert second.url.params["last_visit"] == "1933"


async def test_visit_latest_sends_require_snapshot(client, httpx_mock):
    fixture = load_fixture("visit_latest.json")
    httpx_mock.add_response(json=fixture["body"])
    visit = await client.origins.visit_latest(
        "https://github.com/hylang/hy", require_snapshot=True
    )
    assert visit.snapshot == fixture["body"]["snapshot"]
    request = last_request(httpx_mock)
    assert request.url.path.endswith("/visit/latest/")
    assert request.url.params["require_snapshot"] == "true"


async def test_snapshot_get_reads_one_branch_page(client, httpx_mock):
    httpx_mock.add_response(json=SNAPSHOT["body"])
    snapshot = await client.snapshots.get(SNAPSHOT["body"]["id"])
    assert "1.3.1" in snapshot.branches
    assert snapshot.branches["HEAD"].target_type == "alias"
    assert last_request(httpx_mock).url.path == (
        f"/api/1/snapshot/{SNAPSHOT['body']['id']}/"
    )


async def test_snapshot_get_strips_the_swhid_prefix(client, httpx_mock):
    httpx_mock.add_response(json=SNAPSHOT["body"])
    swhid = f"swh:1:snp:{SNAPSHOT['body']['id']}"
    await client.snapshots.get(swhid)
    assert (
        last_request(httpx_mock).url.path
        == f"/api/1/snapshot/{SNAPSHOT['body']['id']}/"
    )


async def test_iterate_branches_yields_named_branches(client, httpx_mock):
    branch_page = load_fixture("snapshot_branch_page.json")
    httpx_mock.add_response(json=branch_page["body"])
    assert branch_page["body"]["branches"].keys() == {"1.3.1", "HEAD"}
    branches = [
        branch
        async for branch in client.snapshots.iterate_branches(
            SNAPSHOT["body"]["id"], branches_count=2
        )
    ]
    assert [(branch.name, branch.target_type) for branch in branches] == [
        ("1.3.1", "directory"),
        ("HEAD", "alias"),
    ]
    request = last_request(httpx_mock)
    assert request.url.params["branches_count"] == "2"


async def test_known_posts_swhids(client, httpx_mock):
    swhid = "swh:1:cnt:dcb2d732994e615aab0777bfe625bd1f07e486ac"
    httpx_mock.add_response(json={swhid: {"known": True}})
    checks = await client.known.check([swhid])
    assert checks[swhid].known is True
    request = last_request(httpx_mock)
    assert request.method == "POST"
    assert request.url.path == "/api/1/known/"
    assert json.loads(request.content) == [swhid]


async def test_known_splits_chunks_over_the_upstream_cap(client, httpx_mock):
    swhids = [f"swh:1:cnt:{index:040x}" for index in range(1001)]
    for _ in range(2):
        httpx_mock.add_response(json={})
    await client.known.check(swhids)
    sizes = [len(json.loads(request.content)) for request in httpx_mock.get_requests()]
    assert sizes == [1000, 1]


async def test_ping_reads_the_json_pong(client, httpx_mock):
    httpx_mock.add_response(json="pong")
    assert await client.ping() is True


async def test_stats_reads_the_counters(client, httpx_mock):
    fixture = load_fixture("stat_counters.json")
    httpx_mock.add_response(json=fixture["body"])
    stats = await client.stats.get()
    assert stats.origin == fixture["body"]["origin"]
    assert stats.skipped_content == fixture["body"]["skipped_content"]
    assert last_request(httpx_mock).url.path == "/api/1/stat/counters/"
