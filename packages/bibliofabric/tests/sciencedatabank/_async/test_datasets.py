"""The datasets resource: resolve, files, download."""

import hashlib

import pytest

from bibliofabric import (
    APIError,
    ConfigurationError,
    NotFoundError,
    ValidationError,
)
from bibliofabric.sciencedatabank import FileEntry

from ..conftest import (
    DATACITE_URL,
    DATASET,
    DOWNLOAD_URL,
    FOLDER_DATASET,
    LISTING_URL,
    SMALL_DATASET,
    SUBDIR,
    bodies,
    envelope,
    listing,
    load_fixture,
)

DATACITE = load_fixture("sciencedb_datacite.json")
DATACITE_SMALL = load_fixture("datacite_sciencedb.01gqh.json")
LISTING = load_fixture("sciencedb_listing.json")
FOLDER_ROOT = load_fixture("listing_folder_root.json")
FOLDER_SUBDIR = load_fixture("listing_folder_subdir.json")
ERROR_10002 = load_fixture("listing_error_10002.json")
FILE_ID = "8ab5de6379a5b9934a91844a041ca608"
FILE_MD5 = "874898749943a9c50bab343c11bcb170"
XLSX_BYTES = b"PK the recorded file stands in for a real one"
XLSX_MD5 = hashlib.md5(XLSX_BYTES).hexdigest()
XLSX_ENTRY = {
    "id": "5d62325b2b61c3eec33fd4fa5b58aaa2",
    "datasetId": SMALL_DATASET,
    "version": "V1",
    "fileName": "policies.xlsx",
    "path": "/V1/policies.xlsx",
    "md5": XLSX_MD5,
    "suffix": "xlsx",
    "size": len(XLSX_BYTES),
    "dir": False,
    "link": False,
    "url": "",
    "index": 0,
    "parentFileCount": 1,
}
SCRIPT = next(e for e in FOLDER_SUBDIR["data"] if not e["dir"])
SCRIPT_ENTRY = dict(SCRIPT, md5=XLSX_MD5, size=len(XLSX_BYTES))


def folder_pages() -> dict[str, list[dict]]:
    """The recorded tree of FOLDER_DATASET with the script entry's md5 replaced."""
    return {
        "/V1": FOLDER_ROOT["data"],
        SUBDIR: [e if e["dir"] else SCRIPT_ENTRY for e in FOLDER_SUBDIR["data"]],
    }


def paged_root(count: int) -> list[dict]:
    """Build ``count`` file entries of ``/V1`` out of the recorded one."""
    template = LISTING["data"][0]
    entries = []
    for index in range(count):
        entry = dict(template)
        entry.update(
            id=f"{index:032x}",
            path=f"/V1/part_{index:04d}.tar.gz",
            fileName=f"part_{index:04d}.tar.gz",
            index=index,
        )
        entries.append(entry)
    return entries


# --- resolve -----------------------------------------------------------------


async def test_resolve_reads_the_id_and_version_from_datacite(client, httpx_mock):
    httpx_mock.add_response(
        url=f"{DATACITE_URL}/10.57760/sciencedb.018bv", json=DATACITE
    )
    header = await client.datasets.resolve("10.57760/sciencedb.018bv")
    assert header.dataset_id == DATASET
    assert header.listing_version == "V1"
    assert header.version == "V1"
    assert header.doi == "10.57760/sciencedb.018bv"
    request = httpx_mock.get_requests()[0]
    assert request.method == "GET"
    assert str(request.url) == f"{DATACITE_URL}/10.57760/sciencedb.018bv"


async def test_resolve_normalizes_a_resolver_url_and_upper_case(client, httpx_mock):
    httpx_mock.add_response(
        url=f"{DATACITE_URL}/10.57760/sciencedb.018bv", json=DATACITE
    )
    header = await client.datasets.resolve("https://doi.org/10.57760/SCIENCEDB.018BV")
    assert header.dataset_id == DATASET


async def test_resolve_reads_the_fields_of_a_full_record(client, httpx_mock):
    httpx_mock.add_response(
        url=f"{DATACITE_URL}/10.57760/sciencedb.01gqh", json=DATACITE_SMALL
    )
    header = await client.datasets.resolve("10.57760/sciencedb.01gqh")
    assert header.dataset_id == SMALL_DATASET
    assert header.listing_version == "V1"
    assert header.title == (
        "Coded Dataset of Generative Artificial Intelligence Policies for Degree "
        "Theses at 20 Chinese Universities"
    )
    assert len(header.titles) == 2
    assert header.publication_year == 2026
    assert header.sizes == ["20597 bytes", "1 files"]
    assert header.publisher == "Science Data Bank"
    assert (
        header.creators[0]["name"]
        == DATACITE_SMALL["data"]["attributes"]["creators"][0]["name"]
    )
    assert header.types["resourceTypeGeneral"] == "Dataset"


async def test_resolve_refuses_a_doi_of_another_source(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="not a Science Data Bank DOI"):
        await client.datasets.resolve("10.5281/zenodo.3753914")
    assert not httpx_mock.get_requests()


async def test_resolve_of_a_doi_datacite_does_not_hold_is_not_found(client, httpx_mock):
    # The 10.11922 prefix is registered as Handles outside DataCite.
    httpx_mock.add_response(
        url=f"{DATACITE_URL}/10.11922/sciencedb.018bv",
        status_code=404,
        json={"errors": [{"status": "404", "title": "no such DOI"}]},
    )
    with pytest.raises(NotFoundError):
        await client.datasets.resolve("10.11922/sciencedb.018bv")


async def test_resolve_of_a_record_whose_url_names_no_id_is_not_found(
    client, httpx_mock
):
    body = {
        "data": {
            "attributes": {
                "doi": "10.57760/sciencedb.018bv",
                "url": "https://example.org",
            }
        }
    }
    httpx_mock.add_response(url=f"{DATACITE_URL}/10.57760/sciencedb.018bv", json=body)
    with pytest.raises(NotFoundError, match="names no dataSetId"):
        await client.datasets.resolve("10.57760/sciencedb.018bv")


async def test_resolve_of_a_body_that_is_no_record_is_a_validation_error(
    client, httpx_mock
):
    httpx_mock.add_response(
        url=f"{DATACITE_URL}/10.57760/sciencedb.018bv", json={"data": "x"}
    )
    with pytest.raises(ValidationError) as info:
        await client.datasets.resolve("10.57760/sciencedb.018bv")
    assert info.value.raw == {"data": "x"}


# --- files -------------------------------------------------------------------


async def test_files_walks_two_pages_of_one_folder(client, httpx_mock):
    seen = listing({"/V1": paged_root(118)}, httpx_mock)
    entries = await client.datasets.files(DATASET, version="V1")
    assert len(entries) == 118
    assert [e.index for e in entries] == list(range(118))
    assert entries[0].path == "/V1/part_0000.tar.gz"
    assert entries[0].md5 == FILE_MD5
    assert entries[0].size == 5262515423
    assert [b["lastIndex"] for b in bodies(seen)] == [0, 100]
    first = bodies(seen)[0]
    assert first == {
        "dataSetId": DATASET,
        "version": "V1",
        "path": "/V1",
        "lastIndex": 0,
        "pageSize": 100,
    }


async def test_files_walks_folders_breadth_first(client, httpx_mock):
    seen = listing(folder_pages(), httpx_mock)
    entries = await client.datasets.files(FOLDER_DATASET, version="V1")
    assert [e.path for e in entries if e.dir] == [
        SUBDIR,
        f"{SUBDIR}/figures",
        f"{SUBDIR}/results",
        f"{SUBDIR}/results_R",
        f"{SUBDIR}/vitaldb_official",
    ]
    assert [b["path"] for b in bodies(seen)] == [
        "/V1",
        SUBDIR,
        f"{SUBDIR}/figures",
        f"{SUBDIR}/results",
        f"{SUBDIR}/results_R",
        f"{SUBDIR}/vitaldb_official",
    ]
    script = next(e for e in entries if e.path.endswith("F_deepdive.R"))
    assert script.is_file and not script.dir
    assert script.name == "F_deepdive.R"
    assert script.dataset_id == FOLDER_DATASET
    folder = entries[0]
    assert folder.dir and folder.md5 is None and folder.size == 0
    assert folder.create_time.year == 2026


async def test_files_accepts_a_landing_url_and_other_version_spellings(
    client, httpx_mock
):
    seen = listing({"/V2": LISTING["data"]}, httpx_mock)
    url = f"https://www.scidb.cn/detail?dataSetId={DATASET}"
    entries = await client.datasets.files(url, version="2.0.0")
    assert len(entries) == 3
    assert bodies(seen)[0]["version"] == "V2"


async def test_files_of_a_landing_url_keeps_its_version(client, httpx_mock):
    seen = listing({"/V2": LISTING["data"]}, httpx_mock)
    url = f"https://www.scidb.cn/detail?dataSetId={DATASET}&version=V2"
    await client.datasets.files(url)
    assert [b["version"] for b in bodies(seen)] == ["V2"]


async def test_files_without_a_version_probes_upward_and_keeps_the_last(
    client, httpx_mock
):
    seen = listing({"/V1": LISTING["data"], "/V3": LISTING["data"]}, httpx_mock)
    entries = await client.datasets.files(DATASET)
    assert len(entries) == 3
    # V1 has entries, V2 is empty: V1 is the last version, walked once more.
    assert [b["version"] for b in bodies(seen)] == ["V1", "V2", "V1"]
    assert [b["path"] for b in bodies(seen)] == ["/V1", "/V2", "/V1"]


async def test_files_without_a_version_lists_nothing_is_not_found(client, httpx_mock):
    seen = listing({}, httpx_mock)
    with pytest.raises(NotFoundError, match="lists no files"):
        await client.datasets.files("0" * 32)
    assert [b["path"] for b in bodies(seen)] == ["/V1"]


async def test_files_of_an_unknown_dataset_or_a_wrong_version_is_empty(
    client, httpx_mock
):
    # The live route answers code 20000 with an empty page for both misses.
    listing({}, httpx_mock)
    assert await client.datasets.files("0" * 32, version="V1") == []
    assert await client.datasets.files(DATASET, version="V9") == []


async def test_files_refuses_a_doi_and_an_id_it_cannot_read(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="carries no dataSetId"):
        await client.datasets.files("10.57760/sciencedb.018bv")
    with pytest.raises(ConfigurationError, match="names no dataSetId"):
        await client.datasets.files("")
    assert not httpx_mock.get_requests()


async def test_listing_that_answers_another_code_is_an_api_error(client, httpx_mock):
    httpx_mock.add_response(url=LISTING_URL, method="POST", json=ERROR_10002)
    with pytest.raises(APIError, match="code 10002") as info:
        await client.datasets.files(DATASET, version="V1")
    assert info.value.body["code"] == 10002


async def test_entry_that_does_not_validate_is_a_validation_error(client, httpx_mock):
    httpx_mock.add_response(
        url=LISTING_URL, method="POST", json=envelope([{"size": "big"}])
    )
    with pytest.raises(ValidationError) as info:
        await client.datasets.files(DATASET, version="V1")
    assert info.value.model_name == "ListingEnvelope"
    assert info.value.raw["data"] == [{"size": "big"}]


async def test_entry_keeps_the_undocumented_fields(client, httpx_mock):
    httpx_mock.add_response(url=LISTING_URL, method="POST", json=LISTING)
    entry = (await client.datasets.files(DATASET, version="V1"))[0]
    assert entry.id == FILE_ID
    assert entry.checksum == f"md5:{FILE_MD5}"
    assert entry.is_file
    assert entry.model_extra["canBot"] is False
    assert entry.model_extra["fcstr"] == "31253.11.sciencedb.018bv.01FA9DA3"


# --- download ----------------------------------------------------------------


async def test_download_streams_the_entry_and_checks_its_md5(
    client, httpx_mock, tmp_path
):
    httpx_mock.add_response(
        url=f"{DOWNLOAD_URL}?fileId={XLSX_ENTRY['id']}", content=XLSX_BYTES
    )
    entry = FileEntry.model_validate(XLSX_ENTRY)
    path = await client.datasets.download(entry, tmp_path / "out" / "policies.xlsx")
    assert path.read_bytes() == XLSX_BYTES
    request = httpx_mock.get_requests()[0]
    assert str(request.url) == f"{DOWNLOAD_URL}?fileId={XLSX_ENTRY['id']}"
    assert list((tmp_path / "out").iterdir()) == [path]


async def test_download_removes_a_file_whose_md5_does_not_match(
    client, httpx_mock, tmp_path
):
    httpx_mock.add_response(
        url=f"{DOWNLOAD_URL}?fileId={XLSX_ENTRY['id']}", content=b"other bytes"
    )
    entry = FileEntry.model_validate(XLSX_ENTRY)
    dest = tmp_path / "policies.xlsx"
    with pytest.raises(APIError, match="does not match the md5"):
        await client.datasets.download(entry, dest)
    assert list(tmp_path.iterdir()) == []


async def test_download_skips_the_check_when_the_entry_declares_no_md5(
    client, httpx_mock, tmp_path
):
    entry = FileEntry.model_validate(dict(XLSX_ENTRY, md5=""))
    httpx_mock.add_response(
        url=f"{DOWNLOAD_URL}?fileId={XLSX_ENTRY['id']}", content=XLSX_BYTES
    )
    path = await client.datasets.download(entry, tmp_path / "policies.xlsx")
    assert path.read_bytes() == XLSX_BYTES


async def test_download_finds_a_path_in_the_tree(client, httpx_mock, tmp_path):
    listing(folder_pages(), httpx_mock)
    httpx_mock.add_response(
        url=f"{DOWNLOAD_URL}?fileId={SCRIPT_ENTRY['id']}",
        content=XLSX_BYTES,
        is_reusable=True,
    )
    path = await client.datasets.download(
        SCRIPT["path"], tmp_path / "F_deepdive.R", dataset_id=FOLDER_DATASET
    )
    assert path.read_bytes() == XLSX_BYTES
    # A relative path is read against the version root.
    again = await client.datasets.download(
        "07_公开数据仓库/F_deepdive.R", tmp_path / "again.R", dataset_id=FOLDER_DATASET
    )
    assert again.read_bytes() == XLSX_BYTES


async def test_download_of_an_unknown_path_is_not_found(client, httpx_mock, tmp_path):
    listing(folder_pages(), httpx_mock)
    with pytest.raises(NotFoundError, match="has no entry at '/V1/missing.txt'"):
        await client.datasets.download(
            "/V1/missing.txt", tmp_path / "missing.txt", dataset_id=FOLDER_DATASET
        )
    assert list(tmp_path.iterdir()) == []


async def test_download_of_a_path_without_a_dataset_is_a_configuration_error(
    client, httpx_mock, tmp_path
):
    with pytest.raises(ConfigurationError, match="together with dataset_id="):
        await client.datasets.download("/V1/a.txt", tmp_path / "a.txt")
    assert not httpx_mock.get_requests()


@pytest.mark.parametrize(
    "change", [{"dir": True, "md5": ""}, {"link": True, "url": "https://example.org"}]
)
async def test_download_refuses_a_folder_and_a_link(
    client, httpx_mock, tmp_path, change
):
    entry = FileEntry.model_validate(dict(XLSX_ENTRY, **change))
    with pytest.raises(ConfigurationError, match="is not a stored file"):
        await client.datasets.download(entry, tmp_path / "a")
    assert not httpx_mock.get_requests()
