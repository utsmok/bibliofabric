"""Outgoing request shape: paths, params, headers, paging, guards."""

from typing import Any

import pytest

from bibliofabric import ConfigurationError, NotFoundError
from bibliofabric.dryad import DryadBrowseFilters, DryadClient, DryadSearchFilters

from ..conftest import DIGEST, DOI, ENCODED_DOI, FILE_ID, VERSION_ID, load_fixture

BROWSE_PAGE = load_fixture("browse_page.json")
SEARCH_PAGE = load_fixture("search_page.json")
DATASET = load_fixture("dataset.json")
VERSIONS_PAGE = load_fixture("versions_page.json")
VERSION = load_fixture("version.json")
FILES_PAGE = load_fixture("files_page.json")
FILE = load_fixture("file.json")
DIGEST_PAGE = load_fixture("digest_page.json")
NOT_FOUND = load_fixture("notfound.json")
REPORTS = load_fixture("reports.json")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_path(httpx_mock) -> str:
    """Return the raw (still percent-encoded) path of the last request."""
    return last_request(httpx_mock).url.raw_path.decode().split("?", 1)[0]


def last_params(httpx_mock) -> dict[str, str]:
    return dict(last_request(httpx_mock).url.params)


async def test_get_sends_encoded_doi_and_headers(client, httpx_mock):
    httpx_mock.add_response(json=DATASET)
    got = await client.datasets.get(DOI)
    assert got.identifier == DOI
    request = last_request(httpx_mock)
    assert request.method == "GET"
    assert last_path(httpx_mock) == f"/api/v2/datasets/{ENCODED_DOI}"
    assert request.headers["accept"] == "application/json"
    assert request.headers["user-agent"].startswith("bibliofabric.dryad/")


async def test_get_accepts_doi_and_url_spellings(client, httpx_mock):
    for value in (
        "10.5061/dryad.7rh4625",
        "doi:10.5061/dryad.7RH4625",
        "https://doi.org/10.5061/dryad.7rh4625",
        "http://datadryad.org/dataset/doi:10.5061/dryad.7rh4625",
    ):
        httpx_mock.add_response(json=DATASET)
        await client.datasets.get(value)
    paths = [
        r.url.raw_path.decode().split("?", 1)[0] for r in httpx_mock.get_requests()
    ]
    assert paths == [f"/api/v2/datasets/{ENCODED_DOI}"] * 4


async def test_get_rejects_foreign_dois(client, httpx_mock):
    with pytest.raises(ConfigurationError):
        await client.datasets.get("10.5061/figshare.123")
    assert httpx_mock.get_requests() == []


async def test_get_not_found_raises(client, httpx_mock):
    httpx_mock.add_response(json=NOT_FOUND, status_code=404)
    with pytest.raises(NotFoundError):
        await client.datasets.get("doi:10.5061/dryad.nope")


async def test_search_sends_query_and_camel_case_filters(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH_PAGE)
    filters = DryadSearchFilters(
        subject="ecology",
        orcid="0000-0002-1825-0097",
        publication_issn="1234-5678",
        published_since="2020-01-01",
    )
    page = await client.datasets.search(filters, query="climate", page=2, page_size=10)
    assert page.total == SEARCH_PAGE["total"]
    assert last_path(httpx_mock) == "/api/v2/search"
    assert last_params(httpx_mock) == {
        "q": "climate",
        "subject": "ecology",
        "orcid": "0000-0002-1825-0097",
        "publicationISSN": "1234-5678",
        "publishedSince": "2020-01-01",
        "page": "2",
        "per_page": "10",
    }


async def test_search_accepts_mapping_filters(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH_PAGE)
    await client.datasets.search({"funder": "https://ror.org/036b2ww28"})
    params = last_params(httpx_mock)
    assert params["funder"] == "https://ror.org/036b2ww28"
    assert params["page"] == "1"
    assert params["per_page"] == "20"


async def test_browse_hits_the_datasets_route(client, httpx_mock):
    httpx_mock.add_response(json=BROWSE_PAGE)
    filters = DryadBrowseFilters(curation_status="Published")
    page = await client.datasets.browse(filters, page=3, page_size=50)
    assert page.total == BROWSE_PAGE["total"]
    assert last_path(httpx_mock) == "/api/v2/datasets"
    assert last_params(httpx_mock) == {
        "curationStatus": "Published",
        "page": "3",
        "per_page": "50",
    }


async def test_browse_page_size_clamps_to_100(client, httpx_mock):
    httpx_mock.add_response(json=BROWSE_PAGE)
    await client.datasets.browse(page_size=500)
    assert last_params(httpx_mock)["per_page"] == "100"


async def test_versions_lists_a_dataset_family(client, httpx_mock):
    httpx_mock.add_response(json=VERSIONS_PAGE)
    page = await client.datasets.versions(DOI, page=1, page_size=10)
    assert page.total == VERSIONS_PAGE["total"]
    assert page.results[0].id == VERSION_ID
    assert last_path(httpx_mock) == f"/api/v2/datasets/{ENCODED_DOI}/versions"


async def test_version_get_rejects_non_numeric_ids(client, httpx_mock):
    with pytest.raises(ConfigurationError):
        await client.versions.get("not-a-number")
    assert httpx_mock.get_requests() == []


async def test_version_files_lists_files(client, httpx_mock):
    httpx_mock.add_response(json=FILES_PAGE)
    page = await client.versions.files(VERSION_ID, page=1, page_size=5)
    assert page.total == FILES_PAGE["total"]
    assert page.results[0].id == FILE_ID
    assert last_path(httpx_mock) == f"/api/v2/versions/{VERSION_ID}/files"


async def test_by_digest_sends_encoded_digest(client, httpx_mock):
    httpx_mock.add_response(json=DIGEST_PAGE)
    page = await client.files.by_digest(DIGEST)
    assert page.total == DIGEST_PAGE["total"]
    assert last_path(httpx_mock) == f"/api/v2/files/digest/{DIGEST}"
    assert last_params(httpx_mock) == {"page": "1", "per_page": "20"}


async def test_by_digest_rejects_bad_digests(client, httpx_mock):
    for value in ("", "has space", "with/slash"):
        with pytest.raises(ConfigurationError):
            await client.files.by_digest(value)
    assert httpx_mock.get_requests() == []


async def test_reports_names_parses_the_link_list(client, httpx_mock):
    httpx_mock.add_response(json=REPORTS)
    names = await client.reports.names()
    assert names == [
        "datasets_with_possible_articles",
        "orchid_conflicts",
        "pal_withdrawn",
        "sri_lanka_remapping_2025-11-18",
        "pakistan_remapping_2025-11-18",
    ]
    assert last_path(httpx_mock) == "/api/v2/reports"


async def test_report_download_rejects_bad_names(tmp_path, client, httpx_mock):
    for value in ("", "has/slash"):
        with pytest.raises(ConfigurationError):
            await client.reports.download(value, tmp_path / "r.csv")
    assert httpx_mock.get_requests() == []


async def test_report_download_sends_star_accept(tmp_path, client, httpx_mock):
    httpx_mock.add_response(
        content=b"col1,col2\n1,2\n", headers={"content-type": "text/csv"}
    )
    dest = tmp_path / "report.csv"
    got = await client.reports.download("orchid_conflicts", dest)
    assert got == dest
    assert dest.read_bytes().startswith(b"col1,col2")
    request = last_request(httpx_mock)
    assert last_path(httpx_mock) == "/api/v2/reports/orchid_conflicts"
    assert request.headers["accept"] == "*/*"


async def test_dataset_download_streams_a_zip(tmp_path, client, httpx_mock):
    httpx_mock.add_response(
        content=b"PK\x03\x04zip", headers={"content-type": "application/zip"}
    )
    dest = tmp_path / "dataset.zip"
    got = await client.datasets.download(DOI, dest)
    assert got == dest
    request = last_request(httpx_mock)
    assert last_path(httpx_mock) == f"/api/v2/datasets/{ENCODED_DOI}/download"
    assert request.headers["accept"] == "application/zip"


async def test_file_download_streams_bytes(tmp_path, client, httpx_mock):
    httpx_mock.add_response(content=b"file-bytes")
    dest = tmp_path / "data.bin"
    got = await client.files.download(FILE_ID, dest)
    assert got == dest
    assert last_path(httpx_mock) == f"/api/v2/files/{FILE_ID}/download"


async def test_count_reads_the_envelope_total(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH_PAGE)
    got = await client.datasets.count(query="climate")
    assert got == SEARCH_PAGE["total"]
    assert last_params(httpx_mock) == {"q": "climate", "page": "1", "per_page": "1"}


def make_client_factory(settings):
    """Return a callable building a client with extra keyword arguments."""

    def factory(**kwargs: Any) -> DryadClient:
        return DryadClient(settings=settings, **kwargs)

    return factory
