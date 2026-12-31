"""Outgoing request shape: paths, origin URL encoding, paging cursors, guards."""

import json

import httpx
import pytest

from bibliofabric import APIError, ConfigurationError, NotFoundError, ValidationError
from bibliofabric.softwareheritage.ids import swhid_path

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
    assert sorted(sizes, reverse=True) == [1000, 1]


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


async def test_known_rejects_bare_str_and_non_dict_and_bad_flag(client, httpx_mock):
    with pytest.raises(ConfigurationError):
        await client.known.check("swh:1:cnt:dcb2d732994e615aab0777bfe625bd1f07e486ac")
    httpx_mock.add_response(json=["not", "a", "dict"])
    with pytest.raises(APIError):
        await client.known.check(["swh:1:cnt:dcb2d732994e615aab0777bfe625bd1f07e486ac"])
    httpx_mock.add_response(json={"swh:1:cnt:abc": {"known": "not-a-bool"}})
    with pytest.raises(ValidationError):
        await client.known.check(["swh:1:cnt:abc"])


async def test_origin_search_accepts_cursor_without_query_and_quotes_query_chars(
    client, httpx_mock
):
    httpx_mock.add_response(json=[])
    await client.origins.search(
        cursor="https://archive.softwareheritage.org/api/1/origin/search/foo/?offset=10"
    )
    assert last_request(httpx_mock).url.params["offset"] == "10"

    httpx_mock.add_response(json={"url": "https://example.org/a?b=1#c"})
    await client.origins.get("https://example.org/a?b=1#c")
    assert "%3F" in str(last_request(httpx_mock).url)
    assert "%23" in str(last_request(httpx_mock).url)


async def test_contents_accepts_swhid_and_downloads_send_wildcard_accept(
    client, httpx_mock, tmp_path
):
    assert "%20" in swhid_path("swh:1:cnt:abc def")
    httpx_mock.add_response(content=b"blob")
    await client.contents.raw(
        "swh:1:cnt:dcb2d732994e615aab0777bfe625bd1f07e486ac", tmp_path / "blob.bin"
    )
    req = last_request(httpx_mock)
    assert req.url.path == (
        "/api/1/content/sha1_git:dcb2d732994e615aab0777bfe625bd1f07e486ac/raw/"
    )
    assert req.headers["Accept"] == "*/*"

    httpx_mock.add_response(content=b"raw")
    await client.raw.download(
        "swh:1:cnt:dcb2d732994e615aab0777bfe625bd1f07e486ac", tmp_path / "raw.bin"
    )
    assert last_request(httpx_mock).headers["Accept"] == "*/*"

    httpx_mock.add_response(content=b"tar")
    await client.vault.download(
        "flat",
        "swh:1:dir:dcb2d732994e615aab0777bfe625bd1f07e486ac",
        tmp_path / "vault.tar.gz",
    )
    assert last_request(httpx_mock).headers["Accept"] == "*/*"


async def test_snapshots_unsupported_operations(client):
    for method in ("collect", "first", "count"):
        with pytest.raises(ConfigurationError):
            await getattr(client.snapshots, method)()
    with pytest.raises(ConfigurationError):
        client.snapshots.iterate()


async def test_snapshot_search_is_unsupported(client):
    with pytest.raises(ConfigurationError):
        await client.snapshots.search()


async def test_origin_visit_reads_one_visit(client, httpx_mock):
    fixture = load_fixture("visit_by_id.json")
    httpx_mock.add_response(json=fixture["body"])
    visit = await client.origins.visit(
        fixture["body"]["origin"], fixture["body"]["visit"]
    )
    assert visit.snapshot == fixture["body"]["snapshot"]
    assert last_request(httpx_mock).url.path == (
        f"/api/1/origin/{fixture['body']['origin']}/visit/{fixture['body']['visit']}/"
    )


async def test_origin_visits_reads_one_page(client, httpx_mock):
    page = load_fixture("origin_visits_page.json")
    add_page(httpx_mock, page)
    result = await client.origins.visits("https://github.com/hylang/hy", page_size=3)
    assert len(result.results) == len(page["body"])
    request = last_request(httpx_mock)
    assert request.url.path == "/api/1/origin/https://github.com/hylang/hy/visits/"
    assert request.url.params["per_page"] == "3"


async def test_origin_search_metadata_sends_the_fulltext(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH_PAGE["body"])
    page = await client.origins.search_metadata("hy compiler", limit=5)
    assert page.next_cursor is None
    request = last_request(httpx_mock)
    assert request.url.path == "/api/1/origin/metadata-search/"
    assert request.url.params["fulltext"] == "hy compiler"
    assert request.url.params["limit"] == "5"


async def test_origin_count_reads_the_total_header(client, httpx_mock):
    add_page(httpx_mock, SEARCH_PAGE)
    assert await client.origins.count(query="hylang") == int(
        SEARCH_PAGE["x_total_count"]
    )
    with pytest.raises(ConfigurationError):
        await client.origins.count()
    assert len(httpx_mock.get_requests()) == 1


async def test_contents_get_reads_the_content_record(client, httpx_mock):
    payload = load_fixture("content.json")["body"]
    httpx_mock.add_response(json=payload)
    content = await client.contents.get(payload["checksums"]["sha1_git"])
    assert content.swhid == payload["swhid"]
    sha = payload["checksums"]["sha1_git"]
    assert last_request(httpx_mock).url.path == f"/api/1/content/{sha}/"


async def test_contents_language_and_license_facets(client, httpx_mock):
    httpx_mock.add_response(json={"language": "Python"})
    language = await client.contents.language("6b87" + "0" * 36)
    assert language.language == "Python"
    assert last_request(httpx_mock).url.path.endswith("/language/")
    httpx_mock.add_response(json={"licenses": ["GPL-2.0-only"]})
    license = await client.contents.license("6b87" + "0" * 36)
    assert license.licenses == ["GPL-2.0-only"]
    assert last_request(httpx_mock).url.path.endswith("/license/")


async def test_directories_entries_lists_the_children(client, httpx_mock):
    payload = load_fixture("directory_entries.json")["body"]
    httpx_mock.add_response(json=payload)
    entries = await client.directories.entries(payload[0]["dir_id"])
    assert entries[0].name == ".dockerignore"
    assert (
        last_request(httpx_mock).url.path == f"/api/1/directory/{payload[0]['dir_id']}/"
    )


async def test_metadata_origin_intrinsic_and_extrinsic(client, httpx_mock):
    payload = load_fixture("extrinsic_metadata_origin.json")["body"]
    origin = "https://github.com/hylang/hy"
    httpx_mock.add_response(json=payload)
    httpx_mock.add_response(json=payload)
    extrinsic = await client.metadata.origin_extrinsic(origin)
    intrinsic = await client.metadata.origin_intrinsic(origin)
    assert extrinsic[0].name == payload[0]["name"]
    assert intrinsic[0].name == payload[0]["name"]
    first, second = httpx_mock.get_requests()
    assert first.url.path == "/api/1/extrinsic-metadata/origin/"
    assert first.url.params["origin_url"] == origin
    assert second.url.path == "/api/1/intrinsic-metadata/origin/"


async def test_metadata_origin_authorities_lists_providers(client, httpx_mock):
    payload = load_fixture("authorities.json")["body"]
    httpx_mock.add_response(json=payload)
    authorities = await client.metadata.origin_authorities(
        "https://github.com/hylang/hy"
    )
    assert authorities[0].url == "https://pypi.org/"
    assert last_request(httpx_mock).url.path == (
        "/api/1/raw-extrinsic-metadata/origin/authorities/https://github.com/hylang/hy/"
    )


async def test_metadata_iterate_raw_walks_the_link_pages(client, httpx_mock):
    page = load_fixture("raw_extrinsic_metadata.json")
    authority = page["body"][0]["authority"]
    target = page["body"][0]["target"]
    auth = f"{authority['type']} {authority['url']}"
    httpx_mock.add_response(
        json=page["body"],
        headers={
            "Link": '<https://archive.softwareheritage.org/api/1/raw-extrinsic-metadata/swhid/x/?page_token=abc>; rel="next"'
        },
    )
    httpx_mock.add_response(json=[])
    rows = [row async for row in client.metadata.iterate_raw(target, authority=auth)]
    assert len(rows) == len(page["body"])
    assert last_request(httpx_mock).url.params["page_token"] == "abc"


async def test_citation_routes_send_the_format_and_target(client, httpx_mock):
    swhid = "swh:1:cnt:" + "6" * 40
    payload = {
        "format": "bibtex",
        "content": "@misc{software-heritage}",
        "source_swhid": swhid,
    }
    httpx_mock.add_response(json=payload)
    citation = await client.metadata.citation(swhid)
    assert citation.format == "bibtex"
    request = last_request(httpx_mock)
    assert request.url.path == "/api/1/raw-intrinsic-metadata/citation/swhid/"
    assert request.url.params["citation_format"] == "bibtex"
    assert request.url.params["target_swhid"] == swhid
    httpx_mock.add_response(json=payload)
    origin_citation = await client.metadata.origin_citation(
        "https://github.com/hylang/hy"
    )
    assert origin_citation.content == "@misc{software-heritage}"
    request = last_request(httpx_mock)
    assert request.url.path == "/api/1/raw-intrinsic-metadata/citation/origin/"
    assert request.url.params["origin_url"] == "https://github.com/hylang/hy"


async def test_citation_rejects_an_unknown_format(client, httpx_mock):
    with pytest.raises(ConfigurationError):
        await client.metadata.citation("swh:1:cnt:" + "6" * 40, citation_format="ris")
    with pytest.raises(ConfigurationError):
        await client.metadata.origin_citation(
            "https://github.com/hylang/hy", citation_format="ris"
        )
    assert httpx_mock.get_requests() == []


def save_request_payload() -> dict:
    return {
        "id": 7,
        "origin_url": "https://github.com/hylang/hy",
        "visit_type": "git",
        "save_request_date": "2026-01-01T00:00:00+00:00",
        "save_request_status": "accepted",
    }


async def test_saves_get_reads_one_request(client, httpx_mock):
    httpx_mock.add_response(json=save_request_payload())
    saved = await client.saves.get(7)
    assert saved.id == 7 and saved.save_request_status == "accepted"
    assert last_request(httpx_mock).url.path == "/api/1/origin/save/7/"


async def test_saves_for_origin_sends_visit_type_and_origin_url(client, httpx_mock):
    httpx_mock.add_response(json=[save_request_payload()])
    saved = await client.saves.for_origin("git", "https://github.com/hylang/hy")
    assert saved[0].visit_type == "git"
    request = last_request(httpx_mock)
    assert request.url.path == "/api/1/origin/save/"
    assert request.url.params["visit_type"] == "git"
    assert request.url.params["origin_url"] == "https://github.com/hylang/hy"
    with pytest.raises(ConfigurationError):
        await client.saves.for_origin("mercurial", "https://github.com/hylang/hy")
    assert len(httpx_mock.get_requests()) == 1


async def test_saves_bulk_request_reads_one_page(client, httpx_mock):
    httpx_mock.add_response(
        json=[{"origin_url": "https://github.com/hylang/hy", "status": "PENDING"}]
    )
    page = await client.saves.bulk_request("b7a3f2")
    assert page.results[0].origin_url == "https://github.com/hylang/hy"
    request = last_request(httpx_mock)
    assert request.url.path == "/api/1/origin/save/bulk/request/b7a3f2/"


async def test_saves_bulk_request_page_size_guard(client):
    with pytest.raises(ConfigurationError):
        await client.saves.bulk_request("b7a3f2", page_size=10001)


async def test_releases_get_reads_one_release(client, httpx_mock):
    payload = load_fixture("release.json")["body"]
    httpx_mock.add_response(json=payload)
    release = await client.releases.get(payload["id"])
    assert release.name == payload["name"]
    assert last_request(httpx_mock).url.path == f"/api/1/release/{payload['id']}/"
