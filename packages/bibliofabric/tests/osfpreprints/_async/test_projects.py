"""Projects: the GUID helper, GUID resolution, and the files walk."""

import pytest

from bibliofabric.exceptions import ConfigurationError, NotFoundError
from bibliofabric.osfpreprints import OsfFile, Project, osf_guid

from ..conftest import (
    BASE_URL,
    envelope,
    file_record,
    load_fixture,
    node_record,
    page_envelope,
)

PROJECT = "abcde"
CHILD = "fghij"
FOLDER = "560033d38c5e4a3071927cd3"
STORAGE = f"/v2/nodes/{PROJECT}/files/osfstorage/"
NOT_FOUND = {"errors": [{"detail": "Not found."}]}


@pytest.mark.parametrize(
    "value",
    [
        "10.17605/osf.io/ezcuj",
        "10.31219/osf.io/muryv",
        "10.31234/osf.io/abcde",
        "10.31235/osf.io/abcde",
        "10.17605/ezcuj",
        "doi:10.17605/OSF.IO/EZCUJ",
        "https://doi.org/10.31219/osf.io/muryv",
        "https://osf.io/ezcuj/",
        "osf.io/ezcuj/files/osfstorage/x",
        "https://osfdoi.org/ezcuj",
        "ezcuj",
        "EZCUJ",
    ],
)
def test_osf_guid_reads_every_osf_spelling(value):
    assert osf_guid(value) in {"ezcuj", "muryv", "abcde"}


@pytest.mark.parametrize(
    "value",
    [
        "10.2307/40001",
        "https://doi.org/10.2307/40001",
        "https://example.com/ezcuj",
        "https://osf.io/preprints/psyarxiv/muryv_v2/",
        "10.31219/osf.io/muryv_v1",
        "abcdef",
        "",
    ],
)
def test_osf_guid_rejects_anything_else(value):
    with pytest.raises(ConfigurationError, match="Cannot read an OSF GUID"):
        osf_guid(value)


def test_project_reads_the_live_node_payload():
    record = Project.model_validate(load_fixture("node"))
    assert record.id == "ezcuj"
    assert record.type == "nodes"
    assert record.title == "Reproducibility Project: Psychology"
    assert record.category == "project"
    assert record.public is True and record.registration is False
    assert record.current_user_permissions == ["read"]
    assert record.wiki_enabled is True and record.access_requests_enabled is True
    assert record.date_created is not None and record.date_created.year == 2012
    assert record.date_modified is not None and record.date_modified.year == 2025
    assert (
        record.node_license is not None and record.node_license.copyright_holders == []
    )
    assert record.parent_id is None
    assert record.root_id == "ezcuj"
    assert record.html_url == "https://osf.io/ezcuj/"
    assert record.custom_citation is not None
    assert record.custom_citation.endswith("doi:10.17605/OSF.IO/EZCUJ")


async def test_get_reads_the_node_behind_a_url_guid(client, httpx_mock):
    httpx_mock.add_response(json={"data": node_record(PROJECT)})
    project = await client.projects.get("https://osf.io/abcde/")
    assert isinstance(project, Project) and project.id == PROJECT
    assert [request.url.path for request in httpx_mock.get_requests()] == [
        f"/v2/nodes/{PROJECT}/"
    ]


async def test_get_resolves_a_guid_that_is_not_a_node_id(client, httpx_mock):
    httpx_mock.add_response(status_code=404, json=NOT_FOUND)
    httpx_mock.add_response(
        status_code=302, headers={"Location": f"{BASE_URL}/nodes/xyzab/"}
    )
    httpx_mock.add_response(json={"data": node_record("xyzab", title="Resolved")})
    project = await client.projects.get(PROJECT)
    assert project.id == "xyzab" and project.title == "Resolved"
    assert [request.url.path for request in httpx_mock.get_requests()] == [
        f"/v2/nodes/{PROJECT}/",
        f"/v2/guids/{PROJECT}/",
        "/v2/nodes/xyzab/",
    ]


async def test_get_names_the_referent_when_the_guid_is_not_a_project(
    client, httpx_mock
):
    httpx_mock.add_response(status_code=404, json=NOT_FOUND)
    httpx_mock.add_response(
        status_code=302, headers={"Location": f"{BASE_URL}/preprints/{PROJECT}/"}
    )
    with pytest.raises(NotFoundError, match="names a preprint, not a project"):
        await client.projects.get(PROJECT)
    assert len(httpx_mock.get_requests()) == 2


async def test_get_of_an_unknown_guid_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(status_code=404, json=NOT_FOUND)
    httpx_mock.add_response(status_code=404, json=NOT_FOUND)
    with pytest.raises(NotFoundError):
        await client.projects.get(PROJECT)


async def test_a_doi_outside_osf_never_reaches_the_api(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="Cannot read an OSF GUID"):
        await client.projects.get("10.2307/40001")
    assert httpx_mock.get_requests() == []


def _mock_root(httpx_mock, *, folder: bool) -> None:
    """The project record and its storage root on two pages; page 1 holds
    the folder record when ``folder`` is set."""
    httpx_mock.add_response(json={"data": node_record(PROJECT)})
    page_1 = [file_record("aaaa1", "readme.md")]
    if folder:
        page_1.append(file_record(FOLDER, "data", kind="folder"))
    # The reported total must match the records served: the pager keeps
    # asking while it has fetched fewer records than the total.
    total = len(page_1) + 1
    httpx_mock.add_response(
        json=page_envelope(page_1, page=1, next_page=2, total=total, per_page=2)
    )
    httpx_mock.add_response(
        json=envelope([file_record("aaaa2", "paper.pdf")], total=total)
    )


def _mock_folder(httpx_mock) -> None:
    """The folder listing on two pages."""
    httpx_mock.add_response(
        json=page_envelope(
            [file_record("bbbb1", "b1.csv"), file_record("bbbb2", "b2.csv")],
            page=1,
            next_page=2,
            total=3,
            per_page=2,
        )
    )
    httpx_mock.add_response(json=envelope([file_record("bbbb3", "b3.csv")], total=3))


def _mock_child(httpx_mock, *, leaf: bool = True) -> None:
    """One child node, its storage root, and (when ``leaf``) its empty
    child listing."""
    httpx_mock.add_response(json=envelope([node_record(CHILD)], total=1))
    httpx_mock.add_response(json=envelope([file_record("ccccc", "child.pdf")], total=1))
    if leaf:
        httpx_mock.add_response(json=envelope([], total=0))


async def test_files_walks_folders_pages_and_child_nodes(client, httpx_mock):
    _mock_root(httpx_mock, folder=True)
    _mock_folder(httpx_mock)
    _mock_child(httpx_mock)
    files = await client.projects.files(PROJECT)
    assert [record.name for record in files] == [
        "readme.md",
        "paper.pdf",
        "b1.csv",
        "b2.csv",
        "b3.csv",
        "child.pdf",
    ]
    assert all(isinstance(record, OsfFile) for record in files)
    assert files[2].materialized_path == "/b1.csv"
    paths = [request.url.path for request in httpx_mock.get_requests()]
    assert paths == [
        f"/v2/nodes/{PROJECT}/",
        STORAGE,
        STORAGE,
        f"{STORAGE}{FOLDER}/",
        f"{STORAGE}{FOLDER}/",
        f"/v2/nodes/{PROJECT}/children/",
        f"/v2/nodes/{CHILD}/files/osfstorage/",
        f"/v2/nodes/{CHILD}/children/",
    ]
    assert dict(httpx_mock.get_requests()[1].url.params) == {
        "page": "1",
        "page[size]": "100",
    }


async def test_files_depth_zero_stays_in_the_storage_root(client, httpx_mock):
    _mock_root(httpx_mock, folder=True)
    _mock_child(httpx_mock)
    names = [
        record.name for record in await client.projects.files(PROJECT, max_depth=0)
    ]
    assert names == ["readme.md", "paper.pdf", "child.pdf"]


async def test_files_node_cap_stops_the_walk(client, httpx_mock):
    _mock_root(httpx_mock, folder=True)
    _mock_folder(httpx_mock)
    # The storage root and the folder spend the two listings; the child
    # nodes are never listed.
    names = [
        record.name for record in await client.projects.files(PROJECT, max_nodes=2)
    ]
    assert names == ["readme.md", "paper.pdf", "b1.csv", "b2.csv", "b3.csv"]
    assert "/children/" not in {
        request.url.path for request in httpx_mock.get_requests()
    }


async def test_files_node_cap_skips_the_children_of_the_last_node(client, httpx_mock):
    _mock_root(httpx_mock, folder=True)
    _mock_folder(httpx_mock)
    _mock_child(httpx_mock, leaf=False)
    names = [
        record.name for record in await client.projects.files(PROJECT, max_nodes=3)
    ]
    assert names == [
        "readme.md",
        "paper.pdf",
        "b1.csv",
        "b2.csv",
        "b3.csv",
        "child.pdf",
    ]
    assert httpx_mock.get_requests()[-1].url.path == (
        f"/v2/nodes/{CHILD}/files/osfstorage/"
    )


async def test_files_without_a_folder_skips_the_folder_route(client, httpx_mock):
    _mock_root(httpx_mock, folder=False)
    _mock_child(httpx_mock)
    names = [record.name for record in await client.projects.files(PROJECT)]
    assert names == ["readme.md", "paper.pdf", "child.pdf"]


@pytest.mark.parametrize("kwargs", [{"max_depth": -1}, {"max_nodes": 0}])
async def test_files_rejects_caps_below_their_minimum(client, kwargs):
    with pytest.raises(ConfigurationError, match="max_"):
        await client.projects.files(PROJECT, **kwargs)
