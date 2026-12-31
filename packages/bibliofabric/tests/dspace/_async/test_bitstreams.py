"""The bitstreams: read one and download its content, with a checksum check."""

import hashlib

import httpx
import pytest

from bibliofabric import APIError, ConfigurationError, NotFoundError
from bibliofabric.dspace import DspaceClient, DspaceFile

from ..conftest import API, CDN_ASSET, load_json

BITSTREAM = load_json("bitstream.json")
PAGE = load_json("bitstreams_page.json")
UUID = BITSTREAM["uuid"]
DETAIL_URL = f"{API}/core/bitstreams/{UUID}"
CONTENT_URL = f"{DETAIL_URL}/content"
CDN_URL = "https://cdn.example.test/assetstore/162014781943887253431526001585021292924"
PDF_BYTES = b"%PDF-1.6 the recorded file stands in for a real one"
PDF_MD5 = hashlib.md5(PDF_BYTES).hexdigest()
MATCHING_FILE = BITSTREAM | {"checkSum": {"checkSumAlgorithm": "MD5", "value": PDF_MD5}}
"""The bitstream with the checksum of the stand-in bytes."""


def mock_content(httpx_mock, body: bytes = PDF_BYTES):
    httpx_mock.add_response(
        status_code=302, headers={"Location": CDN_URL}, url=CONTENT_URL
    )
    httpx_mock.add_response(
        content=body,
        headers={"content-type": "application/pdf", "content-length": str(len(body))},
        url=CDN_ASSET,
    )


async def test_get_returns_the_bitstream(client, httpx_mock):
    httpx_mock.add_response(json=BITSTREAM, url=DETAIL_URL)
    file = await client.bitstreams.get(UUID)
    assert isinstance(file, DspaceFile)
    assert file.name == "Corrigendum.pdf"
    assert file.content_url == CONTENT_URL
    assert file.metadata["dc.title"][0].value == "Corrigendum.pdf"


async def test_get_of_an_unknown_uuid_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(status_code=404, url=f"{API}/core/bitstreams/x")
    with pytest.raises(NotFoundError):
        await client.bitstreams.get("x")


async def test_download_follows_the_file_store_redirect(client, httpx_mock, tmp_path):
    mock_content(httpx_mock)

    path = await client.bitstreams.download(UUID, tmp_path / "out" / "corrigendum.pdf")

    assert path == tmp_path / "out" / "corrigendum.pdf"
    assert path.read_bytes() == PDF_BYTES
    first, second = httpx_mock.get_requests()
    assert first.url == httpx.URL(CONTENT_URL)
    assert second.url.host == "cdn.example.test"
    # identity keeps the stored bytes intact for a later checksum comparison.
    assert first.headers["accept-encoding"] == "identity"
    assert second.headers["accept-encoding"] == "identity"


async def test_download_accepts_a_file_model(client, httpx_mock, tmp_path):
    mock_content(httpx_mock)
    file = DspaceFile.model_validate(BITSTREAM)
    path = await client.bitstreams.download(file, tmp_path / "c.pdf")
    assert path.read_bytes() == PDF_BYTES
    assert len(httpx_mock.get_requests()) == 2


async def test_download_with_a_matching_checksum_keeps_the_file(
    client, httpx_mock, tmp_path
):
    httpx_mock.add_response(json=MATCHING_FILE, url=DETAIL_URL)
    mock_content(httpx_mock)
    path = await client.bitstreams.download(UUID, tmp_path / "c.pdf", verify=True)
    assert path.read_bytes() == PDF_BYTES
    assert [request.url.path for request in httpx_mock.get_requests()] == [
        f"/server/api/core/bitstreams/{UUID}",
        f"/server/api/core/bitstreams/{UUID}/content",
        "/assetstore/162014781943887253431526001585021292924",
    ]


async def test_download_with_a_wrong_checksum_removes_the_file(
    client, httpx_mock, tmp_path
):
    mock_content(httpx_mock)
    file = DspaceFile.model_validate(BITSTREAM)
    target = tmp_path / "c.pdf"
    with pytest.raises(APIError, match="does not match the declared MD5"):
        await client.bitstreams.download(file, target, verify=True)
    assert not target.exists()
    assert list(tmp_path.iterdir()) == []


async def test_download_without_verify_ignores_the_checksum(
    client, httpx_mock, tmp_path
):
    mock_content(httpx_mock)
    file = DspaceFile.model_validate(BITSTREAM)
    path = await client.bitstreams.download(file, tmp_path / "c.pdf")
    assert path.read_bytes() == PDF_BYTES


async def test_verify_without_a_declared_checksum_is_a_configuration_error(
    client, httpx_mock, tmp_path
):
    file = DspaceFile.model_validate(BITSTREAM | {"checkSum": None})
    with pytest.raises(ConfigurationError, match="declares no checksum"):
        await client.bitstreams.download(file, tmp_path / "c.pdf", verify=True)
    assert not httpx_mock.get_requests()
    assert list(tmp_path.iterdir()) == []


async def test_verify_with_an_unknown_algorithm_is_a_configuration_error(
    client, httpx_mock, tmp_path
):
    file = DspaceFile.model_validate(
        BITSTREAM | {"checkSum": {"checkSumAlgorithm": "CRC32", "value": "abc"}}
    )
    with pytest.raises(ConfigurationError, match="hashlib does not know"):
        await client.bitstreams.download(file, tmp_path / "c.pdf", verify=True)
    assert not httpx_mock.get_requests()
    assert list(tmp_path.iterdir()) == []


async def test_download_of_a_missing_bitstream_raises_not_found(
    client, httpx_mock, tmp_path
):
    httpx_mock.add_response(status_code=404, url=f"{API}/core/bitstreams/x/content")
    with pytest.raises(NotFoundError):
        await client.bitstreams.download("x", tmp_path / "x.pdf")
    assert list(tmp_path.iterdir()) == []


async def test_bitstreams_percent_encode_traversal_and_query_injection(
    settings, tmp_path
):
    captured: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(404)

    payload = "../collections?test=1#"
    async with (
        httpx.AsyncClient(transport=httpx.MockTransport(handler)) as hc,
        DspaceClient(settings=settings, http_client=hc) as dspace,
    ):
        with pytest.raises(NotFoundError):
            await dspace.bitstreams.get(payload)
        with pytest.raises(NotFoundError):
            await dspace.bitstreams.download(payload, tmp_path / "out.bin")

    assert [req.url.raw_path for req in captured] == [
        b"/server/api/core/bitstreams/..%2Fcollections%3Ftest%3D1%23",
        b"/server/api/core/bitstreams/..%2Fcollections%3Ftest%3D1%23/content",
    ]
    assert all(req.url.query == b"" for req in captured)


async def test_bitstreams_reject_empty_dot_segment_and_missing_uuids(client, tmp_path):
    for bad_uuid in ("", "   ", ".", ".."):
        with pytest.raises(ConfigurationError):
            await client.bitstreams.get(bad_uuid)
        with pytest.raises(ConfigurationError):
            await client.bitstreams.download(bad_uuid, tmp_path / "out.bin")
    with pytest.raises(ConfigurationError, match="carries no uuid"):
        await client.bitstreams.download(
            DspaceFile.model_validate({}), tmp_path / "out.bin"
        )
