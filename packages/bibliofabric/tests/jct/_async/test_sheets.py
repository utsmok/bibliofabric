"""The sheets resource: fetch (bytes + rows), downloads, and failures."""

import pytest

from bibliofabric import NotFoundError, ValidationError

from ..conftest import REDIRECT_HOST, load_bytes

ASME = load_bytes("sheet_asme2025delft.csv")
IWA = load_bytes("sheet_iwa2024eifl.csv")
LOCATION = f"{REDIRECT_HOST}/pub/sheet-copy/0ugn8c8eji4b7ihn4kmbacmcp4/*/e@2PACX-sheet?gid=684626521&single=true&output=csv"
SHEET_URL = (
    "https://docs.google.com/spreadsheets/d/e/2PACX-1vQXidMeAqBFuH_"
    "zPF5QDIT4S55hTsprXbwOefF5Fc8vh9SQ3f-I9aQkYiZxro6iInwzzOQkhOmGtSvc/"
    "pub?gid=684626521&single=true&output=csv"
)


def register_sheet(httpx_mock, body: bytes) -> None:
    httpx_mock.add_response(status_code=307, headers={"Location": LOCATION})
    httpx_mock.add_response(
        content=body,
        headers={"Content-Type": "text/csv; charset=UTF-8"},
    )


async def test_fetch_returns_the_bytes_and_the_rows(client, httpx_mock):
    register_sheet(httpx_mock, ASME)
    sheet = await client.sheets.fetch(SHEET_URL)
    assert sheet.url == SHEET_URL
    assert sheet.content == ASME
    assert len(sheet.rows) == 37
    first = sheet.rows[0]
    assert first.journal_name == "Applied Mechanics Reviews"
    assert first.ror_id == "https://ror.org/02e2c7k09"
    assert sheet.rows[1].institution_name == ""


async def test_fetch_sends_the_sheet_url_absolute(client, httpx_mock):
    register_sheet(httpx_mock, ASME)
    await client.sheets.fetch(SHEET_URL)
    first, second = httpx_mock.get_requests()
    assert str(first.url) == SHEET_URL
    assert first.url.host == "docs.google.com"
    assert second.url.host == "fixtures.googleusercontent.com"


async def test_fetch_empty_cells_stay_empty_strings(client, httpx_mock):
    register_sheet(httpx_mock, ASME)
    sheet = await client.sheets.fetch(SHEET_URL)
    assert sheet.rows[0].journal_last_seen == ""
    assert sheet.rows[0].institution_last_seen == ""


async def test_download_streams_the_sheet_atomically(client, httpx_mock, tmp_path):
    register_sheet(httpx_mock, IWA)
    dest = tmp_path / "landing" / "jct" / "agreement" / "iwa2024eifl.csv"
    path = await client.sheets.download(SHEET_URL, dest)
    assert path == dest
    assert dest.read_bytes() == IWA
    assert list(dest.parent.glob("*.part")) == []


async def test_a_404_sheet_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(status_code=404, text="Not Found")
    with pytest.raises(NotFoundError):
        await client.sheets.fetch(SHEET_URL)


async def test_an_html_answer_raises_validation_error(client, httpx_mock):
    httpx_mock.add_response(status_code=307, headers={"Location": LOCATION})
    httpx_mock.add_response(
        content=(
            b"<html><body><p>A Google error page, no CSV columns.</p></body></html>"
        ),
        headers={"Content-Type": "text/html; charset=utf-8"},
    )
    with pytest.raises(ValidationError, match="missing required columns"):
        await client.sheets.fetch(SHEET_URL)


async def test_an_empty_sheet_body_raises_validation_error(client, httpx_mock):
    httpx_mock.add_response(status_code=307, headers={"Location": LOCATION})
    httpx_mock.add_response(content=b"")
    with pytest.raises(ValidationError, match="no header row"):
        await client.sheets.fetch(SHEET_URL)
