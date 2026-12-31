"""Route-specific behavior for the DAG, metadata, and lookup routes."""

import httpx
import pytest

from bibliofabric import AuthError, ConfigurationError, NotFoundError
from bibliofabric.softwareheritage import (
    Extid,
    FiletypeTool,
    SoftwareHeritageClient,
)

from ..conftest import load_fixture

REV = load_fixture("revision.json")["body"]


async def test_revision_log_lists_parents(client, httpx_mock):
    log = load_fixture("revision_log.json")["body"]
    httpx_mock.add_response(json=log)
    entries = await client.revisions.log(REV["id"])
    assert entries[0].message == REV["message"]
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == f"/api/1/revision/{REV['id']}/log/"


async def test_revision_directory_reads_the_root(client, httpx_mock):
    payload = load_fixture("revision_directory.json")["body"]
    httpx_mock.add_response(json=payload)
    root = await client.revisions.directory(REV["id"])
    assert root.type == "dir" and root.revision == REV["id"]
    assert root.content[0].name == ".bzrignore"
    assert httpx_mock.get_requests()[-1].url.path == (
        f"/api/1/revision/{REV['id']}/directory/"
    )


async def test_directories_entry_resolves_a_path(client, httpx_mock):
    payload = load_fixture("directory_entry_path.json")["body"]
    httpx_mock.add_response(json=payload)
    entry = await client.directories.entry(payload["dir_id"], ".github")
    assert entry.name == ".github" and entry.type == "dir"
    assert httpx_mock.get_requests()[-1].url.path == (
        f"/api/1/directory/{payload['dir_id']}/.github/"
    )


async def test_contents_filetype_maps_the_tool_block(client, httpx_mock):
    payload = load_fixture("content_filetype.json")["body"]
    httpx_mock.add_response(json=payload)
    filetype = await client.contents.filetype(payload["id"])
    assert isinstance(filetype.tool, FiletypeTool)
    assert filetype.tool.name == "file"
    assert filetype.mimetype == "text/plain"
    assert httpx_mock.get_requests()[-1].url.path == (
        f"/api/1/content/{payload['id']}/filetype/"
    )


async def test_resolve_sends_the_full_swhid(client, httpx_mock):
    payload = load_fixture("resolve.json")["body"]
    swhid = f"swh:1:cnt:{payload['object_id']}"
    httpx_mock.add_response(json=payload)
    resolved = await client.resolve.get(swhid)
    assert resolved.object_type == "content" and resolved.scheme_version == 1
    assert httpx_mock.get_requests()[-1].url.path == f"/api/1/resolve/{swhid}/"


async def test_extid_by_extid_encodes_type_and_format(client, httpx_mock):
    payload = load_fixture("extid.json")["body"]
    httpx_mock.add_response(json=payload)
    extid = await client.extid.by_extid(
        payload["extid_type"], "raw", payload["extid"], extid_version=1
    )
    assert isinstance(extid, Extid)
    assert extid.target.startswith("swh:1:rev:")
    request = httpx_mock.get_requests()[-1]
    assert request.url.params["extid_version"] == "1"
    assert f"{payload['extid_type']}/raw:" in str(request.url)


async def test_extid_requires_type_and_version_together(client, httpx_mock):
    with pytest.raises(Exception, match="together"):
        await client.extid.targets("swh:1:rev:" + "0" * 40, extid_type="bzr-nodeid")
    assert httpx_mock.get_requests() == []


async def test_metadata_authorities_lists_providers(client, httpx_mock):
    payload = load_fixture("authorities.json")["body"]
    swhid = payload[0]["metadata_list_url"].split("swhid/")[1].split("/")[0]
    httpx_mock.add_response(json=payload)
    authorities = await client.metadata.authorities(swhid)
    assert authorities[0].type == "forge" and authorities[0].url == "https://pypi.org/"
    assert "authority=" not in str(httpx_mock.get_requests()[-1].url)


async def test_metadata_raw_sends_the_authority_and_page_token(client, httpx_mock):
    page = load_fixture("raw_extrinsic_metadata.json")
    authority = page["body"][0]["authority"]
    swhid = page["body"][0]["target"]
    auth = f"{authority['type']} {authority['url']}"
    httpx_mock.add_response(
        json=page["body"],
        headers={
            "Link": '<https://archive.softwareheritage.org/api/1/raw-extrinsic-metadata/swhid/x/?page_token=abc>; rel="next"'
        },
    )
    httpx_mock.add_response(json=[])
    first_page = await client.metadata.raw(swhid, authority=auth)
    assert len(first_page.results) == len(page["body"])
    assert first_page.next_cursor is not None
    second_page = await client.metadata.raw(swhid, authority=auth, page_token="abc")
    assert second_page.results == []
    first, second = httpx_mock.get_requests()
    assert "authority=" in str(first.url)
    assert second.url.params["page_token"] == "abc"


async def test_whereis_requires_authentication(client, httpx_mock):
    payload = load_fixture("unauthorized_whereis.json")["body"]
    httpx_mock.add_response(json=payload, status_code=401)
    with pytest.raises(AuthError):
        await client.provenance.whereis("swh:1:cnt:" + "0" * 40)


async def test_missing_objects_raise_not_found(client, httpx_mock):
    payload = load_fixture("not_found_generic.json")["body"]
    httpx_mock.add_response(json=payload, status_code=404)
    with pytest.raises(NotFoundError):
        await client.revisions.get("0" * 40)


async def test_vault_status_maps_the_task(client, httpx_mock):
    payload = load_fixture("vault_task.json")["body"]
    httpx_mock.add_response(json=payload)
    task = await client.vault.status("flat", payload["swhid"])
    assert task.status == "new" and task.fetch_url.endswith("/raw/")
    assert httpx_mock.get_requests()[-1].url.path == (
        f"/api/1/vault/flat/{payload['swhid']}/"
    )


async def test_forges_list_requests_reads_the_recent_list(client, httpx_mock):
    payload = load_fixture("add_forge_requests.json")["body"]
    httpx_mock.add_response(json=payload)
    requests = await client.forges.list_requests(limit=5)
    assert requests[0].forge_type == "gitlab" and requests[0].status == "PENDING"
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == "/api/1/add-forge/request/list/"
    assert request.url.params["limit"] == "5"


async def test_save_bulk_requests_require_authentication(client, httpx_mock):
    payload = load_fixture("unauthorized_bulk.json")["body"]
    httpx_mock.add_response(json=payload, status_code=401)
    with pytest.raises(AuthError):
        await client.saves.iterate_bulk_requests().__anext__()


async def test_revision_directory_entry_resolves_a_path(client, httpx_mock):
    payload = load_fixture("directory_entry_path.json")["body"]
    httpx_mock.add_response(json=payload)
    entry = await client.revisions.directory_entry(REV["id"], "README.md")
    assert entry.name == payload["name"]
    assert httpx_mock.get_requests()[-1].url.path == (
        f"/api/1/revision/{REV['id']}/directory/README.md/"
    )


async def test_revision_vulnerabilities_returns_the_raw_list(client, httpx_mock):
    payload = [{"vulnerability_id": "CVE-2026-0001", "is_reviewed": True}]
    httpx_mock.add_response(json=payload)
    rows = await client.revisions.vulnerabilities(REV["id"])
    assert rows == payload
    assert httpx_mock.get_requests()[-1].url.path == (
        f"/api/1/revision/{REV['id']}/vulnerabilities/"
    )


async def test_whereare_requires_authentication(client, httpx_mock):
    payload = load_fixture("unauthorized_whereis.json")["body"]
    httpx_mock.add_response(json=payload, status_code=401)
    with pytest.raises(AuthError):
        await client.provenance.whereare(["swh:1:cnt:" + "0" * 40])
    request = httpx_mock.get_requests()[-1]
    assert request.method == "POST"
    assert request.url.path == "/api/1/provenance/whereare/"


async def test_object_routes_percent_encode_traversal_and_query_injection(settings):
    captured: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(404, json={"exception": "NotFoundExc", "reason": "miss"})

    payload = "../stat/counters/?test=1#"
    async with (
        httpx.AsyncClient(transport=httpx.MockTransport(handler)) as hc,
        SoftwareHeritageClient(settings=settings, http_client=hc) as swh,
    ):
        with pytest.raises(NotFoundError):
            await swh.revisions.get(payload)
        with pytest.raises(NotFoundError):
            await swh.directories.entries(payload)
        with pytest.raises(NotFoundError):
            await swh.releases.get(payload)
        with pytest.raises(NotFoundError):
            await swh.saves.get(payload)

    assert [req.url.raw_path for req in captured] == [
        b"/api/1/revision/..%2Fstat%2Fcounters%2F%3Ftest%3D1%23/",
        b"/api/1/directory/..%2Fstat%2Fcounters%2F%3Ftest%3D1%23/",
        b"/api/1/release/..%2Fstat%2Fcounters%2F%3Ftest%3D1%23/",
        b"/api/1/origin/save/..%2Fstat%2Fcounters%2F%3Ftest%3D1%23/",
    ]
    assert all(req.url.query == b"" for req in captured)


async def test_object_routes_reject_empty_and_dot_segment_ids(client):
    for bad_id in ("", "   ", ".", ".."):
        with pytest.raises(ConfigurationError):
            await client.revisions.get(bad_id)
        with pytest.raises(ConfigurationError):
            await client.directories.entries(bad_id)
        with pytest.raises(ConfigurationError):
            await client.releases.get(bad_id)
        with pytest.raises(ConfigurationError):
            await client.snapshots.get(bad_id)
        with pytest.raises(ConfigurationError):
            await client.saves.get(bad_id)
