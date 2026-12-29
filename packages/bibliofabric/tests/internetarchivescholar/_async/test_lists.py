"""The paged lists that hang off one entity: routes, ``limit`` and ``offset``, totals."""

import pytest

from bibliofabric import ValidationError
from bibliofabric.internetarchivescholar import File, Release, ReleaseContrib

from ..conftest import (
    API,
    CONTAINER_ID,
    CREATOR_ID,
    FILE_ID,
    FILE_SHA1,
    JSON,
    RELEASE_ID,
    WORK_ID,
    load_fixture,
    url,
)

FILES = load_fixture("release_files.json")
WORK_RELEASES = load_fixture("work_releases.json")
CONTAINER_RELEASES = load_fixture("container_releases.json")
CONTRIBS = load_fixture("contribs.json")


def requests(httpx_mock):
    return httpx_mock.get_requests()


async def test_release_files_page_by_limit_and_offset(client, httpx_mock):
    httpx_mock.add_response(
        url=url(f"{API}/release/{RELEASE_ID}/files", limit="100", offset="0"),
        json=FILES,
        headers=JSON,
    )
    page = await client.releases.files(RELEASE_ID)
    assert page.total == 3 and len(page) == 1 and page.page == 1
    file = page.results[0]
    assert isinstance(file, File) and file.sha1 == FILE_SHA1
    assert [release.id for release in file.releases] == [RELEASE_ID]
    assert file.capture_urls == [
        "https://web.archive.org/web/20170812195731/http://precedings.nature.com/documents/361/version/1/files/npre2007361-1.pdf",
        "https://web.archive.org/web/20171118103704/https://core.ac.uk/download/pdf/287418.pdf",
    ]
    request = requests(httpx_mock)[0]
    assert (
        request.url.raw_path.decode().split("?")[0]
        == f"{API}/release/{RELEASE_ID}/files"
    )
    assert dict(request.url.params) == {"limit": "100", "offset": "0"}


async def test_a_page_number_becomes_an_offset(client, httpx_mock):
    httpx_mock.add_response(
        url=url(f"{API}/release/{RELEASE_ID}/files", limit="10", offset="10"),
        json=FILES,
        headers=JSON,
    )
    httpx_mock.add_response(
        url=url(f"{API}/release/{RELEASE_ID}/files", limit="10", offset="0"),
        json=FILES,
        headers=JSON,
    )
    second = await client.releases.files(RELEASE_ID, page=2, page_size=10)
    first_small = await client.releases.files(RELEASE_ID, page_size=10)
    assert second.page == 2 and first_small.page == 1
    assert [dict(r.url.params) for r in requests(httpx_mock)] == [
        {"limit": "10", "offset": "10"},
        {"limit": "10", "offset": "0"},
    ]


async def test_a_page_size_above_the_documented_limit_clamps_to_it(client, httpx_mock):
    httpx_mock.add_response(
        url=url(f"{API}/release/{RELEASE_ID}/files", limit="100", offset="0"),
        json=FILES,
        headers=JSON,
    )
    await client.releases.files(RELEASE_ID, page_size=500)
    assert dict(requests(httpx_mock)[0].url.params) == {"limit": "100", "offset": "0"}


async def test_show_hidden_and_raw_parameters_join_the_query(client, httpx_mock):
    httpx_mock.add_response(
        url=url(
            f"{API}/release/{RELEASE_ID}/contribs",
            limit="3",
            offset="2",
            show_hidden="true",
        ),
        json=CONTRIBS,
        headers=JSON,
    )
    page = await client.releases.contribs(
        RELEASE_ID, page_size=3, show_hidden=True, params={"offset": 2}
    )
    assert page.total == 4 and [c.raw_name for c in page.results] == [
        "Heather A. Piwowar",
        "Roger S. Day",
        "Douglas B. Fridsma",
    ]
    assert all(isinstance(c, ReleaseContrib) for c in page.results)
    assert dict(requests(httpx_mock)[0].url.params) == {
        "limit": "3",
        "offset": "2",
        "show_hidden": "true",
    }


async def test_the_other_lists_hit_their_routes(client, httpx_mock):
    routes = [
        ("work", WORK_ID, client.works.releases),
        ("container", CONTAINER_ID, client.containers.releases),
        ("creator", CREATOR_ID, client.creators.releases),
        ("file", FILE_ID, client.files.releases),
    ]
    for route, ident, _ in routes:
        httpx_mock.add_response(
            url=url(f"{API}/{route}/{ident}/releases", limit="100", offset="0"),
            json=WORK_RELEASES,
            headers=JSON,
        )
    work_page = await client.works.releases(WORK_ID)
    assert work_page.total == 1 and isinstance(work_page.results[0], Release)
    assert work_page.results[0].work_id == WORK_ID
    container_page = await client.containers.releases(CONTAINER_ID)
    assert container_page.total == 1
    creator_page = await client.creators.releases(CREATOR_ID)
    file_page = await client.files.releases(FILE_ID)
    assert len(creator_page) == 1 and len(file_page) == 1
    assert [r.url.raw_path.decode().split("?")[0] for r in requests(httpx_mock)] == [
        f"{API}/{route}/{ident}/releases" for route, ident, _ in routes
    ]


async def test_a_container_list_reads_its_own_envelope(client, httpx_mock):
    httpx_mock.add_response(
        url=url(f"{API}/container/{CONTAINER_ID}/releases", limit="100", offset="0"),
        json=CONTAINER_RELEASES,
        headers=JSON,
    )
    page = await client.containers.releases(CONTAINER_ID)
    assert (
        page.total == 6
        and page.results[0].container_id == "8d1db7a8-e989-4ed9-b483-04eedd5bb099"
    )


async def test_a_bad_record_is_skipped_when_asked(client, httpx_mock):
    body = {"items": [{"not": "a file"}, FILES["items"][0]], "count": 2}
    for _ in range(2):
        httpx_mock.add_response(
            url=url(f"{API}/release/{RELEASE_ID}/files", limit="100", offset="0"),
            json=body,
            headers=JSON,
        )
    failures: list[ValidationError] = []
    page = await client.releases.files(RELEASE_ID, on_error="skip", failures=failures)
    assert len(page.results) == 1 and len(failures) == 1
    assert failures[0].raw == {"not": "a file"}
    with pytest.raises(ValidationError):
        await client.releases.files(RELEASE_ID)
