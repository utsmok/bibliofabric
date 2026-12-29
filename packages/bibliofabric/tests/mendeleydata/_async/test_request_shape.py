"""Outgoing request shape: paths, params, headers, error bodies, and OAI-PMH."""

import re

import httpx
import pytest

from bibliofabric import ConfigurationError, NotFoundError
from bibliofabric.exceptions import WithheldError
from bibliofabric.mendeleydata import (
    MendeleyDataClient,
    MendeleyDataDataset,
    MendeleyDataFile,
)

from ..conftest import (
    CUSTOMER_ID,
    DATASET_ID,
    FILE_BUCKET_URL,
    FILE_ID,
    OAI_URL,
    load_fixture,
)

DATASET = load_fixture("dataset.json")
VERSION_1 = load_fixture("dataset_version_1.json")
VERSIONS = load_fixture("versions.json")
FILES_ROOT = load_fixture("files_root.json")
FILES_VERSION = load_fixture("files_version.json")
FILES_TAIL = load_fixture("files_tail.json")
FILE = load_fixture("file.json")
FOLDERS = load_fixture("folders.json")
SNAPSHOT = load_fixture("snapshot.json")
METRICS = load_fixture("metrics.json")
CUSTOMER = load_fixture("customer.json")
FILE_URL = load_fixture("file_url.json")
ERROR_400 = load_fixture("error_400.json")
ERROR_404 = load_fixture("error_404.json")
ERROR_DATASET_404 = load_fixture("error_dataset_404.json")
XML_HEADERS = {"content-type": "application/xml"}


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_path(httpx_mock) -> str:
    return last_request(httpx_mock).url.raw_path.decode().split("?", 1)[0]


def last_params(httpx_mock) -> dict[str, str]:
    return dict(last_request(httpx_mock).url.params)


async def test_get_sends_the_id_and_json_accept(client, httpx_mock):
    httpx_mock.add_response(json=DATASET)
    got = await client.datasets.get(DATASET_ID)
    assert isinstance(got, MendeleyDataDataset)
    assert got.id == DATASET_ID and got.version == 2
    request = last_request(httpx_mock)
    assert request.method == "GET"
    assert last_path(httpx_mock) == "/public-api/datasets/2ysyhzww6t"
    assert last_params(httpx_mock) == {}
    assert request.headers["accept"] == "application/json"
    assert request.headers["user-agent"].startswith("bibliofabric.mendeleydata/")


async def test_get_accepts_id_spellings_and_a_version(client, httpx_mock):
    httpx_mock.add_response(json=DATASET)
    httpx_mock.add_response(json=DATASET)
    await client.datasets.get("2YSYHZWW6T")
    await client.datasets.get("https://data.mendeley.com/datasets/2ysyhzww6t")
    paths = [
        r.url.raw_path.decode().split("?", 1)[0] for r in httpx_mock.get_requests()
    ]
    assert paths == ["/public-api/datasets/2ysyhzww6t"] * 2
    httpx_mock.add_response(json=VERSION_1)
    older = await client.datasets.get(DATASET_ID, version=1)
    assert older.version == 1
    assert last_params(httpx_mock) == {"version": "1"}


async def test_get_rejects_dois_and_bad_arguments(client, httpx_mock):
    for value in ("10.17632/2ysyhzww6t", "doi:10.17632/2ysyhzww6t.2", "not an id", ""):
        with pytest.raises(ConfigurationError):
            await client.datasets.get(value)
    with pytest.raises(ConfigurationError, match="positive integer"):
        await client.datasets.get(DATASET_ID, version=0)
    with pytest.raises(ConfigurationError, match="field selection"):
        await client.datasets.get(DATASET_ID, select=["name"])
    assert httpx_mock.get_requests() == []


async def test_get_by_doi_reads_both_doi_forms(client, httpx_mock):
    httpx_mock.add_response(json=DATASET)
    httpx_mock.add_response(json=VERSION_1)
    latest = await client.datasets.get_by_doi("10.17632/2ysyhzww6t")
    older = await client.datasets.get_by_doi("https://doi.org/10.17632/2ysyhzww6t.1")
    assert latest.version == 2 and older.version == 1
    requests = httpx_mock.get_requests()
    assert [r.url.raw_path.decode().split("?", 1)[0] for r in requests] == [
        "/public-api/datasets/2ysyhzww6t"
    ] * 2
    assert dict(requests[0].url.params) == {}
    assert dict(requests[1].url.params) == {"version": "1"}
    with pytest.raises(ConfigurationError):
        await client.datasets.get_by_doi("10.5061/dryad.7rh4625")


async def test_unknown_dataset_raises_not_found_with_the_response(client, httpx_mock):
    httpx_mock.add_response(json=ERROR_DATASET_404)
    with pytest.raises(NotFoundError, match="dataset not found") as caught:
        await client.datasets.get("zzzzzzzzzz")
    assert caught.value.status_code == 200
    assert caught.value.body == ERROR_DATASET_404
    httpx_mock.add_response(json=ERROR_DATASET_404)
    with pytest.raises(NotFoundError):
        await client.datasets.get(DATASET_ID, version=99)


async def test_versions_lists_every_version(client, httpx_mock):
    httpx_mock.add_response(json=VERSIONS)
    got = await client.datasets.versions(DATASET_ID)
    assert [v.version for v in got] == [1, 2]
    assert last_path(httpx_mock) == "/public-api/datasets/2ysyhzww6t/versions"


async def test_snapshot_selects_the_version_in_the_path(client, httpx_mock):
    httpx_mock.add_response(json=SNAPSHOT)
    snapshot = await client.datasets.snapshot("gzzk9tgzj2")
    assert snapshot.doi == "10.17632/gzzk9tgzj2.1"
    assert last_path(httpx_mock) == "/public-api/datasets/gzzk9tgzj2/snapshot"
    httpx_mock.add_response(json=SNAPSHOT)
    await client.datasets.snapshot("gzzk9tgzj2", version=1)
    assert last_path(httpx_mock) == "/public-api/datasets/gzzk9tgzj2/snapshot/1"
    with pytest.raises(ConfigurationError):
        await client.datasets.snapshot("gzzk9tgzj2", version=-1)


async def test_files_sends_folder_and_version(client, httpx_mock):
    httpx_mock.add_response(json=FILES_VERSION)
    files = await client.datasets.files(DATASET_ID, folder_id="root", version=1)
    assert [f.filename for f in files] == ["green-mbpt-CPC.zip"]
    assert isinstance(files[0], MendeleyDataFile)
    assert last_path(httpx_mock) == "/public-api/datasets/2ysyhzww6t/files"
    assert last_params(httpx_mock) == {"folder_id": "root", "version": "1"}
    with pytest.raises(ConfigurationError):
        await client.datasets.files(DATASET_ID, folder_id="  ", version=1)
    with pytest.raises(ConfigurationError):
        await client.datasets.files(DATASET_ID, folder_id="root", version=0)


async def test_files_rejected_request_and_unknown_version(client, httpx_mock):
    httpx_mock.add_response(json=ERROR_400)
    with pytest.raises(ConfigurationError, match="status 400"):
        await client.datasets.files(DATASET_ID, folder_id="nofolder", version=1)
    httpx_mock.add_response(json=ERROR_404)
    with pytest.raises(NotFoundError, match="status 404") as caught:
        await client.datasets.files(DATASET_ID, folder_id="root", version=99)
    assert (
        caught.value.response is not None and caught.value.response.status_code == 200
    )


async def test_iter_files_walks_the_root_and_every_folder(client, httpx_mock):
    httpx_mock.add_response(json=FILES_ROOT)
    httpx_mock.add_response(json=FOLDERS)
    httpx_mock.add_response(json=FILES_VERSION)
    httpx_mock.add_response(json=FILES_TAIL[:1])
    names = [
        f.filename async for f in client.datasets.iter_files("m28wjdvdsj", version=1)
    ]
    assert len(names) == 2 + 1 + 1
    requests = httpx_mock.get_requests()
    assert [r.url.path for r in requests] == [
        "/public-api/datasets/m28wjdvdsj/files",
        "/public-api/datasets/m28wjdvdsj/folders/1",
        "/public-api/datasets/m28wjdvdsj/files",
        "/public-api/datasets/m28wjdvdsj/files",
    ]
    listing = [r for r in requests if "folder_id" in r.url.params]
    assert [r.url.params["folder_id"] for r in listing] == [
        "root",
        FOLDERS[0]["id"],
        FOLDERS[1]["id"],
    ]
    assert all(r.url.params["version"] == "1" for r in listing)


async def test_folders_and_one_file(client, httpx_mock):
    httpx_mock.add_response(json=FOLDERS)
    folders = await client.datasets.folders("m28wjdvdsj", 1)
    assert [f.name for f in folders] == ["Leg 1 FR", "Leg 2 FL"]
    assert last_path(httpx_mock) == "/public-api/datasets/m28wjdvdsj/folders/1"
    httpx_mock.add_response(json=FILE)
    file = await client.datasets.file(DATASET_ID, FILE_ID, version=1)
    assert file.id == FILE_ID
    assert last_path(httpx_mock) == f"/public-api/datasets/2ysyhzww6t/files/{FILE_ID}"
    assert last_params(httpx_mock) == {"version": "1"}
    with pytest.raises(ConfigurationError):
        await client.datasets.file(DATASET_ID, " ")
    # The single-file route serves the files of the latest version only: a
    # file of an older version answers an error body for status 404, with or
    # without the version parameter (2026-12-29).
    httpx_mock.add_response(json=ERROR_404)
    with pytest.raises(NotFoundError):
        await client.datasets.file(DATASET_ID, "0acb52b4-ace0-450b-82ab-a2a60e8bd7c8")


async def test_file_url_and_download_file(client, httpx_mock, tmp_path):
    httpx_mock.add_response(json=FILE_URL)
    httpx_mock.add_response(json=FILE_URL)
    url = await client.datasets.file_url(DATASET_ID, FILE_ID)
    viewed = await client.datasets.file_url(DATASET_ID, FILE_ID, version=2, viewed=True)
    assert url == viewed == FILE_BUCKET_URL
    paths = [
        r.url.raw_path.decode().split("?", 1)[0] for r in httpx_mock.get_requests()
    ]
    assert paths == [
        f"/public-api/datasets/2ysyhzww6t/files/{FILE_ID}/file_downloaded",
        f"/public-api/datasets/2ysyhzww6t/files/{FILE_ID}/file_viewed",
    ]
    httpx_mock.add_response(json=FILE_URL)
    httpx_mock.add_response(content=b"file-bytes")
    dest = tmp_path / "file.zip"
    got = await client.datasets.download_file(DATASET_ID, FILE_ID, dest)
    assert got == dest and dest.read_bytes() == b"file-bytes"
    assert str(httpx_mock.get_requests()[-1].url) == FILE_BUCKET_URL


async def test_withheld_and_unexpected_error_bodies(client, httpx_mock):
    httpx_mock.add_response(json={"error": 451})
    with pytest.raises(WithheldError):
        await client.datasets.file(DATASET_ID, FILE_ID)
    httpx_mock.add_response(json={"error": {"message": "boom", "status": 503}})
    with pytest.raises(Exception, match="status 503: boom"):
        await client.datasets.get(DATASET_ID)


async def test_exists_reads_the_record_with_get(client, httpx_mock):
    httpx_mock.add_response(json=DATASET)
    assert await client.datasets.exists(DATASET_ID) is True
    httpx_mock.add_response(json=ERROR_DATASET_404)
    assert await client.datasets.exists("zzzzzzzzzz") is False
    assert {r.method for r in httpx_mock.get_requests()} == {"GET"}


async def test_metrics_and_customers(client, httpx_mock):
    httpx_mock.add_response(json=METRICS)
    metrics = await client.metrics.get(DATASET_ID)
    assert metrics.dataset_views == 276
    assert last_path(httpx_mock) == "/public-api/dataset_metrics/datasets/2ysyhzww6t"
    httpx_mock.add_response(json=ERROR_404)
    assert await client.metrics.exists("zzzzzzzzzz") is False
    httpx_mock.add_response(json=CUSTOMER)
    customer = await client.customers.get(CUSTOMER_ID)
    assert customer.name == "Mendeley Guests"
    assert last_path(httpx_mock) == f"/public-api/customers/{CUSTOMER_ID}"


async def test_batch_get_sends_one_request_per_id(client, httpx_mock):
    httpx_mock.add_response(json=VERSION_1)
    httpx_mock.add_response(json=ERROR_DATASET_404)
    got = await client.datasets.batch_get(
        [DATASET_ID, "zzzzzzzzzz", "2YSYHZWW6T", DATASET_ID]
    )
    assert set(got) == {DATASET_ID}
    assert got[DATASET_ID].version == 1
    assert len(httpx_mock.get_requests()) == 2
    assert await client.datasets.batch_get([]) == {}
    with pytest.raises(ConfigurationError, match="field selection"):
        await client.datasets.batch_get([DATASET_ID], select=["name"])


async def test_list_operations_stay_unsupported(client, httpx_mock):
    for resource in (client.datasets, client.metrics, client.customers):
        for name in ("search", "iterate", "collect", "first", "count"):
            with pytest.raises(ConfigurationError, match=name):
                getattr(resource, name)()
    with pytest.raises(ConfigurationError, match="batch_get is disabled"):
        await client.customers.batch_get([CUSTOMER_ID])
    assert httpx_mock.get_requests() == []


EMPTY_LIST = """<?xml version="1.0" encoding="UTF-8"?>
<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">
  <responseDate>2026-12-29T01:30:00Z</responseDate>
  <request verb="ListRecords">https://data.mendeley.com/oai</request>
  <ListRecords><resumptionToken/></ListRecords>
</OAI-PMH>
"""


def oai_page(text: str):
    return {"text": text, "headers": XML_HEADERS}


async def test_oai_endpoint_follows_the_base_url(settings):
    async with MendeleyDataClient(
        settings=settings, base_url="https://example.org/api"
    ) as md:
        assert md.oai._endpoint == "https://example.org/oai"
        assert md.oai._error_status is None


async def test_oai_identify_and_record_walk(client, httpx_mock):
    httpx_mock.add_response(
        url=f"{OAI_URL}?verb=Identify", **oai_page(load_fixture("oai_identify.xml"))
    )
    identify = await client.oai.identify()
    assert identify.identify is not None
    assert identify.identify.repository_name == "Mendeley Data"
    assert identify.identify.admin_emails == ["data-queries@mendeley.com"]

    page = load_fixture("oai_listrecords_dc.xml")
    token = re.search(r"<resumptionToken>([^<]+)", page)
    assert token is not None
    first = httpx.URL(
        OAI_URL, params={"verb": "ListRecords", "metadataPrefix": "oai_dc"}
    )
    next_token = token.group(1) + "page2"
    later = httpx.URL(
        OAI_URL, params={"verb": "ListRecords", "resumptionToken": token.group(1)}
    )
    last = httpx.URL(
        OAI_URL, params={"verb": "ListRecords", "resumptionToken": next_token}
    )
    httpx_mock.add_response(url=first, **oai_page(page))
    httpx_mock.add_response(
        url=later, **oai_page(page.replace(token.group(1), next_token))
    )
    httpx_mock.add_response(url=last, **oai_page(EMPTY_LIST))
    records = [record async for record in client.oai.iterate_records("oai_dc")]
    assert len(records) == 4
    identifiers = [record.header.identifier for record in records if record.header]
    assert (
        identifiers
        == [
            "oai:data.mendeley.com/jxj8bn2vyf.3",
            "oai:data.mendeley.com/74d8vrszn7.1",
        ]
        * 2
    )
    dublin_core = records[0].dublin_core
    assert dublin_core is not None and dublin_core.publisher == ["Mendeley Data"]
    assert [r.url.params["verb"] for r in httpx_mock.get_requests()] == [
        "Identify",
        "ListRecords",
        "ListRecords",
        "ListRecords",
    ]
    assert httpx_mock.get_requests()[1].headers["accept"].startswith("application/xml")

    datacite = httpx.URL(
        OAI_URL, params={"verb": "ListRecords", "metadataPrefix": "datacite"}
    )
    httpx_mock.add_response(
        url=datacite, **oai_page(load_fixture("oai_listrecords_datacite.xml"))
    )
    one = await client.oai.list_records("datacite")
    assert len(one.records) == 2 and one.resumption_token is not None
    assert one.records[0].dublin_core is None
    assert one.records[0].metadata_prefix == "datacite"
    assert "10.17632/jxj8bn2vyf.3" in (one.records[0].metadata or "")


async def test_oai_error_document_raises(client, httpx_mock):
    httpx_mock.add_response(
        url=f"{OAI_URL}?verb=ListSets", **oai_page(load_fixture("oai_error.xml"))
    )
    with pytest.raises(ConfigurationError, match="Illegal OAI verb"):
        await client.oai.list_sets()
