"""The Wayback Machine download of a capture: raw form, bare headers, rate class."""

import httpx
import pytest

from bibliofabric import ConfigurationError

from ..conftest import API, RAW_WAYBACK, WAYBACK

PDF = b"%PDF-1.4 the archived copy\n%%EOF\n"


def requests(httpx_mock):
    return httpx_mock.get_requests()


async def test_download_requests_the_raw_form_with_only_a_user_agent(
    client, httpx_mock, tmp_path
):
    httpx_mock.add_response(
        url=RAW_WAYBACK, content=PDF, headers={"content-type": "application/pdf"}
    )
    target = await client.releases.download_capture(WAYBACK, tmp_path / "paper.pdf")
    assert target == tmp_path / "paper.pdf" and target.read_bytes() == PDF
    request = requests(httpx_mock)[0]
    assert str(request.url) == RAW_WAYBACK
    assert request.method == "GET"
    assert request.headers["accept"] == "*/*"
    assert request.headers["user-agent"]
    assert not request.headers["accept"].startswith("application/json")
    assert list(tmp_path.iterdir()) == [target]


async def test_a_raw_url_stays_as_it_is(client, httpx_mock, tmp_path):
    httpx_mock.add_response(url=RAW_WAYBACK, content=PDF)
    await client.releases.download_capture(RAW_WAYBACK, tmp_path / "a.pdf")
    assert str(requests(httpx_mock)[0].url) == RAW_WAYBACK


async def test_a_url_that_is_not_a_capture_is_refused(client, httpx_mock, tmp_path):
    with pytest.raises(ConfigurationError, match="Wayback capture URL"):
        await client.releases.download_capture(
            "https://example.org/a.pdf", tmp_path / "a.pdf"
        )
    assert requests(httpx_mock) == []
    assert list(tmp_path.iterdir()) == []


async def test_wayback_requests_get_their_own_rate_class(client):
    assert client._rate_class(httpx.Request("GET", RAW_WAYBACK)) == "wayback"
    assert (
        client._rate_class(
            httpx.Request("GET", f"https://scholar.archive.org/{API}/health")
        )
        == "default"
    )
