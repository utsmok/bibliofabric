"""The Open Data bucket: versions, objects, manifests, downloads."""

import hashlib
from datetime import UTC, datetime

import httpx
import pytest

from bibliofabric import APIError, ConfigurationError, NotFoundError
from bibliofabric.pmc import ObjectInfo

from ..conftest import OPENDATA_ORIGIN, OPENDATA_ROOT, load_fixture

ROOT = httpx.URL(OPENDATA_ORIGIN)
VERSIONS_TWO = load_fixture("s3_versions_two.xml")
VERSIONS_EMPTY = load_fixture("s3_versions_empty.xml")
PAGE1 = load_fixture("s3_objects_page1.xml")
PAGE2 = load_fixture("s3_objects_page2.xml")
LISTING_1817752 = load_fixture("s3_objects_pmc1817752.xml")
NO_SUCH_KEY = load_fixture("s3_folder_not_found.xml")
MANIFEST_1817752 = load_fixture("manifest_pmc1817752.1.json")
MANIFEST_MANUSCRIPT = load_fixture("manifest_author_manuscript.json")
MANIFEST_LICENSE_NULL = load_fixture("manifest_license_null.json")
MANIFEST_VERSION2 = load_fixture("manifest_version2.json")
VERSIONS_12000804 = VERSIONS_TWO.replace("PMC11370360", "PMC12000804")
PAGE2_11370360 = PAGE2.replace("PMC10009402", "PMC11370360")
TOKEN_PAGE1 = (
    "1J7k5opk1nUaBj7QJ0OoZ1xXoV5mbPyqB2bcB81wjr99GGXZoh3DVc5d0076OSg2"
    "EED6oIc5fkWUP20CsUPRSgXnkk8n86WS1"
)
PDF_BYTES = b"%PDF-1.4 the recorded object stands in for a real one"
PDF_MD5 = hashlib.md5(PDF_BYTES).hexdigest()


def last_request(httpx_mock) -> httpx.Request:
    return httpx_mock.get_requests()[-1]


def last_params(httpx_mock) -> dict[str, str]:
    return dict(last_request(httpx_mock).url.params)


async def test_versions_returns_the_numbers_of_the_folders(client, httpx_mock):
    httpx_mock.add_response(content=VERSIONS_TWO, url=OPENDATA_ROOT)
    assert await client.opendata.versions("PMC11370360") == [1, 2]
    assert last_request(httpx_mock).url.path == "/"
    assert last_params(httpx_mock) == {
        "list-type": "2",
        "prefix": "PMC11370360.",
        "delimiter": "/",
    }


@pytest.mark.parametrize(
    "pmcid",
    ["11370360", "https://pmc.ncbi.nlm.nih.gov/articles/PMC11370360/"],
)
async def test_versions_accepts_the_pmcid_forms(client, httpx_mock, pmcid):
    httpx_mock.add_response(content=VERSIONS_TWO, url=OPENDATA_ROOT)
    assert await client.opendata.versions(pmcid) == [1, 2]
    assert last_params(httpx_mock)["prefix"] == "PMC11370360."


async def test_versions_of_an_article_outside_the_bucket_is_empty(client, httpx_mock):
    httpx_mock.add_response(content=VERSIONS_EMPTY, url=OPENDATA_ROOT)
    assert await client.opendata.versions("PMC99999999") == []


async def test_versions_rejects_an_id_that_is_no_pmcid(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="is not a PMCID"):
        await client.opendata.versions("10.1371/journal.pone.0000308")
    with pytest.raises(ConfigurationError, match="without a version"):
        await client.opendata.versions("PMC11370360.2")
    assert not httpx_mock.get_requests()


async def test_versions_rejects_a_folder_that_is_no_version(client, httpx_mock):
    body = VERSIONS_TWO.replace("PMC11370360.2/", "PMC11370360.notes/")
    httpx_mock.add_response(content=body, url=OPENDATA_ROOT)
    with pytest.raises(APIError, match="Unexpected prefix 'PMC11370360.notes/'"):
        await client.opendata.versions("PMC11370360")


async def test_objects_walks_the_continuation_pages(client, httpx_mock):
    httpx_mock.add_response(content=PAGE1, url=OPENDATA_ROOT)
    httpx_mock.add_response(content=PAGE2, url=OPENDATA_ROOT)
    objects = await client.opendata.objects("PMC10009402", version=1)
    first, second = httpx_mock.get_requests()
    assert first.url.path == "/"
    assert dict(first.url.params) == {"list-type": "2", "prefix": "PMC10009402.1/"}
    assert "continuation-token" not in first.url.params
    assert dict(second.url.params) == {
        "list-type": "2",
        "prefix": "PMC10009402.1/",
        "continuation-token": TOKEN_PAGE1,
    }
    assert len(objects) == 8
    pdf = objects[1]
    assert isinstance(pdf, ObjectInfo)
    assert pdf.key == "PMC10009402.1/PMC10009402.1.pdf"
    assert pdf.name == "PMC10009402.1.pdf"
    assert pdf.size == 168815
    assert pdf.etag == '"e3ed5c4234595c6cc6f60a45118f7ce0"'
    assert pdf.md5 == "e3ed5c4234595c6cc6f60a45118f7ce0"
    assert pdf.last_modified == datetime(2026, 2, 22, 20, 33, 37, tzinfo=UTC)
    assert pdf.model_extra["StorageClass"] == "STANDARD"
    assert objects[-1].key == "PMC10009402.1/S0033291721002701_tab4.jpg"


async def test_objects_lists_every_object_of_a_real_listing(client, httpx_mock):
    httpx_mock.add_response(content=LISTING_1817752, url=OPENDATA_ROOT)
    objects = await client.opendata.objects("PMC1817752", version=1)
    assert len(objects) == 13
    assert {object_.name for object_ in objects} >= {
        "PMC1817752.1.json",
        "PMC1817752.1.pdf",
        "PMC1817752.1.txt",
        "PMC1817752.1.xml",
    }
    assert all(object_.key.startswith("PMC1817752.1/") for object_ in objects)


async def test_objects_of_the_latest_version_lists_the_versions_first(
    client, httpx_mock
):
    httpx_mock.add_response(content=VERSIONS_TWO, url=OPENDATA_ROOT)
    httpx_mock.add_response(content=PAGE2_11370360, url=OPENDATA_ROOT)
    objects = await client.opendata.objects("PMC11370360")
    first, second = httpx_mock.get_requests()
    assert first.url.params["delimiter"] == "/"
    assert second.url.params["prefix"] == "PMC11370360.2/"
    assert len(objects) == 3


async def test_objects_of_an_article_without_a_version_is_not_found(client, httpx_mock):
    httpx_mock.add_response(content=VERSIONS_EMPTY, url=OPENDATA_ROOT)
    with pytest.raises(NotFoundError, match="no article version"):
        await client.opendata.objects("PMC99999999")
    assert len(httpx_mock.get_requests()) == 1


async def test_manifest_reads_the_recorded_manifest(client, httpx_mock):
    httpx_mock.add_response(
        json=MANIFEST_1817752, url=ROOT.join("metadata/PMC1817752.1.json")
    )
    manifest = await client.opendata.manifest("PMC1817752", version=1)
    assert last_request(httpx_mock).url.path == "/metadata/PMC1817752.1.json"
    assert manifest.pmcid == "PMC1817752"
    assert manifest.version == 1
    assert manifest.pmid == "17375194"
    assert manifest.doi == "10.1371/journal.pone.0000308"
    assert manifest.title.startswith("Sharing Detailed Research Data")
    assert manifest.license_code == "CC BY"
    assert manifest.is_pmc_openaccess is True
    assert manifest.is_manuscript is False
    assert manifest.is_historical_ocr is False
    assert manifest.is_retracted is False
    assert manifest.versioned_pmcid == "PMC1817752.1"
    assert manifest.pdf_url == (
        "s3://pmc-oa-opendata/PMC1817752.1/PMC1817752.1.pdf"
        "?md5=8ef76029f7b5866bc3d97a942acc7e05"
    )
    assert len(manifest.media_urls) == 9
    assert manifest.xml_url.endswith("?md5=b527768d881de3fc60e15081eb8a1812")


async def test_manifest_of_an_author_manuscript(client, httpx_mock):
    """The TDM licence, a manuscript id, no PDF, and no media."""
    httpx_mock.add_response(
        json=MANIFEST_MANUSCRIPT, url=ROOT.join("metadata/PMC10000309.1.json")
    )
    manifest = await client.opendata.manifest("PMC10000309", version=1)
    assert manifest.is_manuscript is True
    assert manifest.is_pmc_openaccess is False
    assert manifest.license_code == "TDM"
    assert manifest.mid == "NIHMS1875253"
    assert manifest.pdf_url is None
    assert manifest.media_urls == []


async def test_manifest_keeps_a_missing_licence_as_none(client, httpx_mock):
    httpx_mock.add_response(
        json=MANIFEST_LICENSE_NULL, url=ROOT.join("metadata/PMC10000397.1.json")
    )
    manifest = await client.opendata.manifest("PMC10000397", version=1)
    assert manifest.license_code is None
    assert manifest.is_pmc_openaccess is True


async def test_manifest_of_the_latest_version_lists_the_versions_first(
    client, httpx_mock
):
    httpx_mock.add_response(content=VERSIONS_12000804, url=OPENDATA_ROOT)
    httpx_mock.add_response(
        json=MANIFEST_VERSION2, url=ROOT.join("metadata/PMC12000804.2.json")
    )
    manifest = await client.opendata.manifest("PMC12000804")
    assert last_request(httpx_mock).url.path == "/metadata/PMC12000804.2.json"
    assert manifest.version == 2
    assert manifest.versioned_pmcid == "PMC12000804.2"


async def test_manifest_of_an_unknown_version_is_not_found(client, httpx_mock):
    httpx_mock.add_response(
        content=NO_SUCH_KEY,
        status_code=404,
        url=ROOT.join("metadata/PMC11370360.9.json"),
    )
    with pytest.raises(NotFoundError, match="NoSuchKey"):
        await client.opendata.manifest("PMC11370360", version=9)


async def test_download_streams_the_object_and_drops_the_md5_parameter(
    client, httpx_mock, tmp_path
):
    url = f"s3://pmc-oa-opendata/PMC10009402.1/PMC10009402.1.pdf?md5={PDF_MD5}"
    httpx_mock.add_response(
        content=PDF_BYTES, url=ROOT.join("PMC10009402.1/PMC10009402.1.pdf")
    )
    path = await client.opendata.download(url, tmp_path / "out" / "article.pdf")
    assert last_request(httpx_mock).url.path == "/PMC10009402.1/PMC10009402.1.pdf"
    assert last_request(httpx_mock).url.query == b""
    assert path.read_bytes() == PDF_BYTES


async def test_download_accepts_a_key_and_an_object(client, httpx_mock, tmp_path):
    httpx_mock.add_response(content=PDF_BYTES, url=ROOT.join("k/a.txt"))
    path = await client.opendata.download("k/a.txt", tmp_path / "a.txt")
    assert path.read_bytes() == PDF_BYTES
    info = ObjectInfo.model_validate(
        {
            "Key": "k/a.txt",
            "Size": 1,
            "ETag": f'"{PDF_MD5}"',
            "LastModified": "2026-06-27T13:02:02.000Z",
        }
    )
    httpx_mock.add_response(content=PDF_BYTES, url=ROOT.join("k/a.txt"))
    again = await client.opendata.download(info, tmp_path / "b.txt")
    assert again.read_bytes() == PDF_BYTES


async def test_download_accepts_an_https_url_of_the_bucket(
    client, httpx_mock, tmp_path
):
    httpx_mock.add_response(
        content=PDF_BYTES, url=ROOT.join("k/a.pdf"), is_reusable=True
    )
    url = f"{OPENDATA_ORIGIN}k/a.pdf?md5={PDF_MD5}"
    path = await client.opendata.download(url, tmp_path / "a.pdf")
    assert path.read_bytes() == PDF_BYTES
    assert last_request(httpx_mock).url.query == b""


async def test_download_removes_a_file_whose_md5_does_not_match(
    client, httpx_mock, tmp_path
):
    url = f"s3://pmc-oa-opendata/PMC1.1/PMC1.1.pdf?md5={'0' * 32}"
    httpx_mock.add_response(content=PDF_BYTES, url=ROOT.join("PMC1.1/PMC1.1.pdf"))
    with pytest.raises(APIError, match="does not match the md5"):
        await client.opendata.download(url, tmp_path / "article.pdf")
    assert not (tmp_path / "article.pdf").exists()
    assert list(tmp_path.iterdir()) == []


async def test_download_skips_the_check_when_the_source_declares_no_md5(
    client, httpx_mock, tmp_path
):
    httpx_mock.add_response(content=PDF_BYTES, url=ROOT.join("k/a.pdf"))
    path = await client.opendata.download("k/a.pdf", tmp_path / "a.pdf")
    assert path.read_bytes() == PDF_BYTES


async def test_download_rejects_another_bucket_and_an_empty_key(client, httpx_mock):
    with pytest.raises(
        ConfigurationError, match="not an object of the pmc-oa-opendata"
    ):
        await client.opendata.download("s3://other-bucket/a.pdf", "a.pdf")
    with pytest.raises(ConfigurationError, match="is not an object of the bucket at"):
        await client.opendata.download(
            "https://other-bucket.s3.amazonaws.com/a.pdf", "a.pdf"
        )
    with pytest.raises(ConfigurationError, match="names no object key"):
        await client.opendata.download("s3://pmc-oa-opendata/", "a.pdf")
    assert not httpx_mock.get_requests()


@pytest.mark.parametrize(
    ("body", "fragment"),
    [
        ("request timeout", "not valid XML"),
        ("<ListBucketResult></ListBucketResult>", "Expected a ListBucketResult"),
        ("<Error><Code>SlowDown</Code></Error>", "Expected a ListBucketResult"),
    ],
)
async def test_answer_that_is_no_listing_raises_api_error(
    client, httpx_mock, body, fragment
):
    httpx_mock.add_response(content=body, url=OPENDATA_ROOT)
    with pytest.raises(APIError, match=fragment):
        await client.opendata.versions("PMC11370360")
