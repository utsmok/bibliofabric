"""The agreements resource: index reads, the redirect hop, and downloads.

Responses are registered in request order without URLs, the way the
Google published-CSV route answers: a ``307`` to a
``googleusercontent.com`` host, then the CSV body.
"""

import pytest

from bibliofabric import ConfigurationError, NotFoundError, ValidationError
from bibliofabric.jct import AgreementIndexEntry, JctClient
from bibliofabric.jct.dialect import JCT_INDEX_URL

from ..conftest import REDIRECT_HOST, load_bytes

INDEX = load_bytes("index_head.csv")
LOCATION = f"{REDIRECT_HOST}/pub/3ropqptqom1b57lc45egbob1oo/0ugn8c8eji4b7ihn4kmbacmcp4/1796852355000/101305396009257112504/*/e@2PACX-pub?gid=1130349201&single=true&output=csv"


def register_redirect(httpx_mock, body: bytes) -> None:
    httpx_mock.add_response(
        status_code=307,
        headers={"Location": LOCATION},
    )
    httpx_mock.add_response(
        content=body,
        headers={"Content-Type": "text/csv; charset=UTF-8"},
    )


async def test_list_returns_one_entry_per_row(client, httpx_mock):
    register_redirect(httpx_mock, INDEX)
    entries = await client.agreements.list()
    assert len(entries) == 4
    assert [entry.esac_id for entry in entries] == [
        "iwa2024eifl",
        "sn2026caul",
        "iop2026tubitak",
        "sn2026caul",
    ]
    assert entries[1].relationship == "Hybrid & OA"


async def test_list_follows_the_redirect_to_googleusercontent(client, httpx_mock):
    register_redirect(httpx_mock, INDEX)
    await client.agreements.list()
    first, second = httpx_mock.get_requests()
    assert first.url.host == "docs.google.com"
    assert first.url.path.startswith("/spreadsheets/d/e/2PACX-")
    assert dict(first.url.params) == {
        "gid": "1130349201",
        "single": "true",
        "output": "csv",
    }
    assert second.url.host == "fixtures.googleusercontent.com"


async def test_requests_carry_the_csv_accept_header_and_contact_ua(
    httpx_mock, settings
):
    register_redirect(httpx_mock, INDEX)
    async with JctClient(settings=settings) as client:
        await client.agreements.list()
    request = httpx_mock.get_requests()[0]
    assert request.headers["accept"] == "text/csv, */*"
    assert request.headers["user-agent"].startswith("bibliofabric.jct/")


async def test_mailto_lands_in_the_user_agent(httpx_mock, settings):
    httpx_mock.add_response(status_code=307, headers={"Location": LOCATION})
    httpx_mock.add_response(content=INDEX)
    polite_settings = settings.model_copy(
        update={"mailto": "openaccess-support@utwente.nl"}
    )
    async with JctClient(settings=polite_settings) as polite:
        await polite.agreements.list()
    assert (
        "openaccess-support@utwente.nl"
        in httpx_mock.get_requests()[0].headers["user-agent"]
    )


async def test_download_streams_the_index_atomically(client, httpx_mock, tmp_path):
    register_redirect(httpx_mock, INDEX)
    dest = tmp_path / "landing" / "jct" / "index.csv"
    path = await client.agreements.download(dest)
    assert path == dest
    assert dest.read_bytes() == INDEX
    leftovers = list(dest.parent.glob("*.part"))
    assert leftovers == []


async def test_download_overwrites_an_existing_file(client, httpx_mock, tmp_path):
    dest = tmp_path / "index.csv"
    dest.write_bytes(b"stale")
    register_redirect(httpx_mock, INDEX)
    await client.agreements.download(dest)
    assert dest.read_bytes() == INDEX


async def test_list_raises_validation_error_on_a_layout_change(client, httpx_mock):
    httpx_mock.add_response(status_code=307, headers={"Location": LOCATION})
    httpx_mock.add_response(
        content=b"ESAC ID,End Date,C/A Only,Last Reviewed\nx,2026-12-31,yes,2026-06-17\n"
    )
    with pytest.raises(ValidationError, match="Data URL"):
        await client.agreements.list()


async def test_a_row_without_a_data_url_still_lists(client, httpx_mock):
    register_redirect(httpx_mock, INDEX)
    entries = await client.agreements.list()
    tubitak = [entry for entry in entries if entry.esac_id == "iop2026tubitak"]
    assert tubitak[0].data_url == ""


async def test_fetching_the_urlless_entry_raises_configuration_error(client):
    entry = AgreementIndexEntry.model_validate(
        {"ESAC ID": "iop2026tubitak", "Data URL": ""}
    )
    with pytest.raises(ConfigurationError, match="no Data URL"):
        await client.sheets.fetch(entry.data_url)


async def test_a_404_index_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(status_code=404, text="Not Found")
    with pytest.raises(NotFoundError):
        await client.agreements.list()


async def test_fetch_returns_the_bytes_and_the_rows(client, httpx_mock):
    """fetch() serves both halves of the index from one request."""
    register_redirect(httpx_mock, INDEX)
    index = await client.agreements.fetch()
    assert index.url == JCT_INDEX_URL
    assert len(index.rows) == 4
    assert index.rows[1].relationship == "Hybrid & OA"


async def test_fetch_content_matches_the_registered_body(client, httpx_mock):
    register_redirect(httpx_mock, INDEX)
    index = await client.agreements.fetch()
    assert index.content == INDEX
    first, second = httpx_mock.get_requests()
    assert first.url.host == "docs.google.com"
    assert second.url.host == "fixtures.googleusercontent.com"


async def test_list_reads_the_rows_of_fetch(client, httpx_mock):
    register_redirect(httpx_mock, INDEX)
    entries = await client.agreements.list()
    register_redirect(httpx_mock, INDEX)
    index = await client.agreements.fetch()
    assert index.rows == entries
