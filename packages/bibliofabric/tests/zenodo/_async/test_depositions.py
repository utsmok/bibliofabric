"""Tests for Zenodo depositions and OAuth2 client_credentials auth."""

from pathlib import Path

import pytest

from bibliofabric.auth import ClientCredentialsAuth
from bibliofabric.exceptions import APIError, ConfigurationError
from bibliofabric.zenodo import ZenodoClient

DRAFT = {
    "id": 12345,
    "conceptrecid": "12344",
    "state": "unsubmitted",
    "submitted": False,
    "metadata": {"title": "OJB Dump", "upload_type": "dataset"},
    "links": {
        "bucket": "https://zenodo.org/api/files/bucket-abc",
        "latest_draft": "https://zenodo.org/api/deposit/depositions/12346",
    },
}

PUBLISHED = {
    **DRAFT,
    "id": 12345,
    "state": "done",
    "submitted": True,
    "doi": "10.5281/zenodo.12345",
    "conceptdoi": "10.5281/zenodo.12344",
}


async def test_create_update_publish_deposition(httpx_mock, settings):
    httpx_mock.add_response(method="POST", json=DRAFT)
    httpx_mock.add_response(method="PUT", json=DRAFT)
    httpx_mock.add_response(method="POST", json=PUBLISHED)

    async with ZenodoClient(settings=settings, api_token="tok") as client:
        created = await client.depositions.create(metadata={"title": "OJB Dump"})
        assert created.id == 12345
        assert created.state == "unsubmitted"

        updated = await client.depositions.update(
            12345, {"title": "OJB Dump", "upload_type": "dataset"}
        )
        assert updated.id == 12345

        published = await client.depositions.publish(12345)
        assert published.doi == "10.5281/zenodo.12345"
        assert published.submitted is True

    reqs = httpx_mock.get_requests()
    assert reqs[0].url.path == "/api/deposit/depositions"
    assert reqs[0].headers["authorization"] == "Bearer tok"
    assert reqs[1].url.path == "/api/deposit/depositions/12345"
    assert reqs[2].url.path == "/api/deposit/depositions/12345/actions/publish"


async def test_upload_file_from_path_and_bytes(httpx_mock, settings, tmp_path: Path):
    f = tmp_path / "dump.parquet"
    f.write_bytes(b"PAR1DATA")
    uploaded_payload = {
        "id": "file-1",
        "filename": "dump.parquet",
        "filesize": 8,
        "checksum": "abc",
    }
    httpx_mock.add_response(method="GET", json=DRAFT)
    httpx_mock.add_response(method="PUT", json=uploaded_payload)
    httpx_mock.add_response(
        method="PUT", json={**uploaded_payload, "filename": "x.bin"}
    )

    async with ZenodoClient(settings=settings, api_token="tok") as client:
        entry = await client.depositions.upload_file(12345, f)
        assert entry.filename == "dump.parquet"
        entry2 = await client.depositions.upload_file(
            12345,
            b"BIN",
            filename="x.bin",
            bucket_url="https://zenodo.org/api/files/bucket-abc",
        )
        assert entry2.filename == "x.bin"

    reqs = httpx_mock.get_requests()
    assert str(reqs[1].url) == "https://zenodo.org/api/files/bucket-abc/dump.parquet"
    assert reqs[1].content == b"PAR1DATA"
    assert str(reqs[2].url) == "https://zenodo.org/api/files/bucket-abc/x.bin"


async def test_upload_file_validation_errors(settings):
    async with ZenodoClient(settings=settings, api_token="tok") as client:
        with pytest.raises(ConfigurationError, match="filename"):
            await client.depositions.upload_file(12345, b"BIN")
        with pytest.raises(ConfigurationError, match="plain file name"):
            await client.depositions.upload_file(
                12345,
                b"BIN",
                filename="../escape.bin",
                bucket_url="https://zenodo.org/api/files/bucket-abc",
            )


async def test_new_version_follows_latest_draft(httpx_mock, settings):
    new_draft = {**DRAFT, "id": 12346}
    httpx_mock.add_response(method="POST", json=DRAFT)
    httpx_mock.add_response(method="GET", json=new_draft)

    async with ZenodoClient(settings=settings, api_token="tok") as client:
        draft = await client.depositions.new_version(12345)
        assert draft.id == 12346

    reqs = httpx_mock.get_requests()
    assert reqs[0].url.path == "/api/deposit/depositions/12345/actions/newversion"
    assert reqs[1].url.path == "/api/deposit/depositions/12346"


async def test_delete_file_targets_the_draft_file(httpx_mock, settings):
    httpx_mock.add_response(method="DELETE", status_code=204)
    async with ZenodoClient(settings=settings, api_token="tok") as client:
        await client.depositions.delete_file(12346, "f1e2-d3")
    req = httpx_mock.get_requests()[0]
    assert req.method == "DELETE"
    assert req.url.path == "/api/deposit/depositions/12346/files/f1e2-d3"


async def test_new_version_errors_when_latest_draft_missing(httpx_mock, settings):
    httpx_mock.add_response(method="POST", json={**DRAFT, "links": {}})
    async with ZenodoClient(settings=settings, api_token="tok") as client:
        with pytest.raises(APIError, match="latest_draft"):
            await client.depositions.new_version(12345)


async def test_oauth_client_credentials_strategy_configured(settings):
    async with ZenodoClient(
        settings=settings,
        oauth_client_id="cid",
        oauth_client_secret="csec",
    ) as client:
        assert isinstance(client._auth, ClientCredentialsAuth)
        assert client._auth._token_url == "https://zenodo.org/oauth/token"
        assert client._auth._scope == "deposit:write deposit:actions"
        assert client._auth._token_auth_method == "post"
        assert client._dialect.max_page_size == 100
